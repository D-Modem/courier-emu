"""3453C host interface, driven by the recovered ROM and resident instructions.

The first loader writes data RAM, which aliases external program RAM at
1000..7FFF. No payload words are installed by this transport: the DSP's IN
instructions do that. Runtime uses the same ASIC at DSP I/O 8057..805F.

The 3453B (supervisor 2.1.x) uses the same loader protocol from its own,
larger ROM. We do not distribute that ROM. `--dsp-rom` gives a copy read from
a board, and `profile_3453b` gives the differences.
"""
from dataclasses import dataclass

from . import boot_rom

#: The 3453B's on-chip ROM is 8K words (TMS320C51 class).
ROM_3453B_WORDS = 0x2000


@dataclass(frozen=True)
class Profile3453:
    """What differs between the 3453 boards' DSP ROMs and residents."""

    name: str
    rom: bytes
    #: DSP I/O address of the host interface (8057..), or 0 where the ROM
    #: and resident reach it as memory-mapped registers (57..5B).
    io_base: int
    #: Data RAM that aliases external program RAM, if any.
    shared_window: tuple[int, int] | None
    #: The poll loop of the ROM loader. When the DSP is there, the board is ready.
    loader_pc: int
    #: (from, to): a jump that replaces the board wiring through which reset
    #: gets to the loader. This model does not have that wiring.
    loader_jump: tuple[int, int] | None
    #: The resident runtime loader's destination pointer.
    overlay_cell: int
    #: Whether the runtime loader runs from INT2 (else from the main loop).
    overlay_irq: bool
    overlay_steps: int
    #: The supervisor paces the DSP set-up with real delay loops. If the model
    #: skips them, the mailbox ring overflows before the frame interrupt reads it.
    supervisor_paced: bool = False
    #: The DSP's own call-progress detector qualifies dial tone, so the line
    #: must carry it until the supervisor starts to dial.
    dsp_qualifies_dial_tone: bool = False


def profile_3453c() -> Profile3453:
    return Profile3453("3453C", boot_rom.mask_rom_3453c(), 0x8000, (0x1000, 0x7FFF),
                       0xF61, None, 0x7F62, True, 20000)


def profile_3453b(rom: bytes) -> Profile3453:
    """The 3453B (25 MHz, supervisor 2.1.x) with its on-chip ROM supplied.

    Its loader uses the protocol of the 3453C at memory-mapped 57..5B. Bit 8
    of 57 signals a group, and the loader acknowledges it with 0100. Bit 9
    signals the end. Reset gets to the loader through a BIO sequence at
    0DE5/0E18, and the wiring of the board decides that sequence. Thus the
    model jumps to 0E1A after the ROM sets its registers. The runtime loader
    of the 2.1.1 resident (8138) keeps its pointer in FF62. It acknowledges a
    group with 0300, and it runs from the main loop, which serial frames wake.
    """
    if len(rom) != ROM_3453B_WORDS * 2:
        raise ValueError(
            f"a 3453B DSP ROM is {ROM_3453B_WORDS} words, got {len(rom) // 2}")
    return Profile3453("3453B", bytes(rom), 0, None, 0x0E28, (0x0DE5, 0x0E1A),
                       0xFF62, False, 400000,
                       supervisor_paced=True, dsp_qualifies_dial_tone=True)


class Board3453:

    def __init__(self, bridge, profile: Profile3453 | None = None,
                 mclk: int | None = None):
        self.bridge = bridge
        self.profile = profile = profile or profile_3453c()
        self.started = False
        self.identity_reported = False
        self.destination = bridge.image.dsp_program_segments()[0][0]
        self.entry = self.destination
        self.groups = 0
        self.words_verified = 0
        self.finished = False
        self.header = 0
        self.word = 0
        self.data_window = bytearray(12)
        self.overlay_pending = False
        self.overlay_mark = 0
        self.overlay_groups = 0
        self.core.configure_host_mailbox()
        self.core.configure_si3034_codec()
        if profile.io_base:
            self.core.set_host_io_base(profile.io_base)
        if profile.shared_window:
            self.core.library.courier_c5x_set_shared_window(self.core.handle, *profile.shared_window)
        self.core.load_rom(profile.rom)
        if mclk:
            self.core.set_codec_mclk(mclk)
        self.core.set_mpmc_pin(0)
        self.core.load_program(bytes(len(bridge.expected_bootstrap)), self.destination)
        self.core.set_io(0x57, 0)
        self.core.set_pc(0)

    @property
    def core(self):
        return self.bridge.core

    def reset(self):
        self.identity_reported = False
        self.started = False
        self.finished = False
        self.groups = 0
        self.overlay_pending = False
        self.overlay_groups = 0
        self.data_window[:] = bytes(12)
        self.destination = self.bridge._download_destination
        self.entry = self.destination
        self.core.set_io(0x57, 0)

    def start(self):
        if self.started:
            return
        self.core.set_io(0x58, self.entry)
        jump = self.profile.loader_jump
        for _ in range(0x1000):
            pc = self.core.state()['pc']
            if jump and pc == jump[0]:
                self.core.set_pc(jump[1])
                continue
            if pc == self.profile.loader_pc:
                break
            self.core.step(1)
        else:
            raise RuntimeError(f'{self.profile.name} ROM did not reach loader: {self.core.state()}')
        self.started = True

    def commit(self, finish=False):
        self.start()
        b = self.bridge
        core = self.core
        payload = bytes(b.window)
        if not finish:
            for n in range(4):
                core.set_io(0x58 + n, int.from_bytes(payload[2 * n:2 * n + 2], 'little'))
        before = core.io_port_stats([0x57]).get('0x57', {}).get('writes', 0)
        core.set_io(0x57, core.io(0x57) | (0x200 if finish else 0x100))
        for _ in range(0x1000):
            core.step(1)
            if core.io_port_stats([0x57]).get('0x57', {}).get('writes', 0) > before:
                break
        else:
            raise RuntimeError('3453C DSP loader failed to acknowledge')
        if finish:
            self.finished = True
            b.launched = True
            if b.bootstraps:
                b.active = True
            # The DSP executes BACC; the host does not install an entry PC.
            for _ in range(16):
                if core.state()['pc'] == self.entry:
                    break
                core.step(1)
            else:
                raise RuntimeError('3453C ROM did not enter downloaded resident')
            core.set_io(0x57, 6)
            b._runtime_mode = True
            b._runtime_ready = True
            return
        installed = b''.join((core.program(self.destination + n).to_bytes(2, 'little') for n in range(4)))
        if installed != payload:
            raise RuntimeError(f'3453C ROM download mismatch at {self.destination:04X}')
        self.words_verified += 4
        self.destination += 4
        self.groups += 1
        b.bootstrap.extend(payload)
        b.transfer_commands += 1
        if len(b.bootstrap) >= b.bootstrap_target_size:
            b.bootstrap_match = b.bootstrap[:b.bootstrap_target_size] == b.expected_bootstrap
            if not b.bootstrap_match:
                raise RuntimeError('3453C resident differs from transfer')
            b.active = True
            b.bootstraps += 1
            b._last_bootstrap_bytes = len(b.bootstrap)
            b._last_bootstrap_match = True

    def overlay_commit(self):
        core = self.core
        b = self.bridge
        destination = core.register(0x1f)
        payload = bytes(b.window)
        for n in range(4):
            core.set_io(0x58 + n, int.from_bytes(payload[2 * n:2 * n + 2], 'little'))
        before = core.io_port_stats([0x57]).get('0x57', {}).get('writes', 0)
        core.set_io(0x57, core.io(0x57) | 0x200)
        if self.profile.overlay_irq:
            core.interrupt(1)
        for _ in range(self.profile.overlay_steps):
            core.step(1)
            stats = core.io_port_stats([0x57]).get('0x57', {})
            if stats.get('writes', 0) > before and stats.get('last_write') == 0x300:
                break
        else:
            raise RuntimeError(f"3453C overlay did not acknowledge at {destination:04X}, PC={core.state()['pc']:04X}")
        # The loader restores BMAR from its saved pointer at 1158, then
        # records the completed transfer's end in 7F62 at 116B. Foreground
        # code can use BMAR meanwhile, so its pre-interrupt value is unrelated.
        destination = (core.data(self.profile.overlay_cell) - 4) & 0xffff
        actual = b''.join(core.program((destination + n) & 0xffff).to_bytes(2, 'little')
                          for n in range(4))
        if actual != payload:
            raise RuntimeError(f'3453C overlay mismatch at {destination:04X}')
        self.overlay_groups += 1
        b.overlay_words_verified += 4

    def write(self, port, size, value, pc=None):
        b = self.bridge
        value &= 0xff
        if self.finished and 0x40 <= port <= 0x56 and port % 2 == 0:
            # Six bidirectional holding words. Host writes feed DSP IN;
            # DSP OUT has its own holding register, read by the host below.
            channel, half = divmod((port - 0x40) // 2, 2)
            self.data_window[channel * 2 + half] = value
        if self.finished and port in (0x18, 0x1a):
            # Low bank posts CPU-to-DSP words; high bank releases received
            # slots. DSP PA6 uses the same banks, with write-to-clear ACKs.
            bits = value & 0x3f
            if port == 0x18:
                for channel in range(6):
                    if bits & (1 << channel):
                        offset = channel * 2
                        word = int.from_bytes(self.data_window[offset:offset + 2], 'little')
                        self.core.set_io(0x58 + channel, word)
                self.core.post_data_channels(bits)
            else:
                self.core.ack_data_channels(bits)
            return
        if port in b._lanes:
            _, lane = b._lanes[port]
            b.window[lane] = value
            return
        if port == 0x1e:
            if value == 1 and (not self.finished):
                self.commit()
            elif value == 2 and (not self.finished):
                self.commit(finish=True)
            elif self.finished and value == 4:
                if self.overlay_groups:
                    self.overlay_groups = 0
                else:
                    self.overlay_pending = True
                    self.overlay_mark = self.core.data_write_count(self.profile.overlay_cell)
            elif self.finished and value == 2:
                self.overlay_commit()
            return
        if port in (0x58, 0x5a):
            shift = 8 if port == 0x5a else 0
            self.header = self.header & ~(0xff << shift) | value << shift
            return
        if port in (0x5c, 0x5e):
            shift = 8 if port == 0x5e else 0
            self.word = self.word & ~(0xff << shift) | value << shift
            return
        if port == 0x1c and self.finished:
            status = self.core.io(0x57)
            if value & 2:
                if b._runtime_inbound:
                    tag, word = b._runtime_inbound.popleft()
                    b._runtime_inbound_delivered[f'{tag:04x}:{word:04x}'] += 1
                self.core.set_io(0x57, status | 2)
                status |= 2
            if value & 1:
                self.core.set_io(0x5e, self.header)
                self.core.set_io(0x5f, self.word)
                self.core.set_io(0x57, status | 1)
                b._record_runtime_message((self.header, self.word), pc)
                b.host_messages_delivered += 1

    def report_codec_identity(self):
        if not self.finished or self.identity_reported:
            return
        state = self.core.codec_state()
        registers = state['registers']
        if not state['rate_programmed'] or registers[6] & 0x18:
            return
        # ASIC power-up report, not a DSP-originated message or an ATI patch.
        # CBID/REVB are sampled from the native serial codec's register model.
        identity = ((registers[13] >> 6) & 1) << 4 | ((registers[13] >> 2) & 0xF)
        if self.bridge.codec is not None:
            identity = self.bridge.codec.codec.revision
        self.bridge._queue_runtime_message(0x7B, identity)
        self.identity_reported = True

    def read(self, port, size):
        b = self.bridge
        if self.finished and port in (0x18, 0x1a):
            host = self.core.data_channel_status()
            return host >> (8 if port == 0x1a else 0) & 0xff
        if self.finished and 0x40 <= port <= 0x56 and port % 2 == 0:
            channel, half = divmod((port - 0x40) // 2, 2)
            return self.core.io_output(0x58 + channel) >> (half * 8) & 0xff
        if port == 0x1C:
            self.report_codec_identity()
        if not self.finished and port in (0x1c, 0x1e):
            return (1 << size * 8) - 1
        if port == 0x1e:
            if self.overlay_pending:
                if self.core.data_write_count(self.profile.overlay_cell) == self.overlay_mark:
                    return 3
                self.overlay_pending = False
            return 7
        if port == 0x1c:
            status = self.core.io(0x57)
            return (0 if status & 1 else 1) | (2 if b._runtime_inbound or not status & 2 else 0)
        if port in (0x58, 0x5a, 0x5c, 0x5e):
            if b._runtime_inbound:
                tag, word = b._runtime_inbound[0]
            else:
                tag, word = (self.core.io_output(0x5e), self.core.io_output(0x5f))
            data = tag if port in (0x58, 0x5a) else word
            return data >> (8 if port in (0x5a, 0x5e) else 0) & 0xff
        return None
