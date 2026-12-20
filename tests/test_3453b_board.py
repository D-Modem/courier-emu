"""The 3453B profile: what it changes, checked without its (undistributed) ROM."""
from collections import Counter
from dataclasses import replace
from types import SimpleNamespace

import pytest

from courier_emu.board3453 import ROM_3453B_WORDS, profile_3453b
from courier_emu.bridge import DIAL_TONE_TAG, CourierDspBridge
from courier_emu.cli import _worker_command, build_parser
from courier_emu.daa import CourierDaa
from courier_emu.machine import CourierMachine

BLANK_ROM = bytes(ROM_3453B_WORDS * 2)


def test_profile_takes_only_a_whole_rom():
    with pytest.raises(ValueError, match="8192 words"):
        profile_3453b(BLANK_ROM[:-2])
    profile = profile_3453b(BLANK_ROM)
    assert profile.name == "3453B"
    # Memory-mapped host interface, entered past the board's BIO sequence.
    assert profile.io_base == 0 and profile.shared_window is None
    assert profile.loader_jump == (0x0DE5, 0x0E1A)
    assert profile.overlay_cell == 0xFF62 and not profile.overlay_irq
    assert profile.supervisor_paced and profile.dsp_qualifies_dial_tone


def _machine(profile, finished):
    machine = CourierMachine.__new__(CourierMachine)
    machine.dsp_bridge = SimpleNamespace(
        board3453=SimpleNamespace(profile=profile, finished=finished))
    return machine


def test_supervisor_waits_run_once_a_paced_resident_is_loaded():
    paced = profile_3453b(BLANK_ROM)
    assert not _machine(paced, finished=False)._paced_3453_runtime()
    assert _machine(paced, finished=True)._paced_3453_runtime()
    unpaced = replace(paced, supervisor_paced=False)
    assert not _machine(unpaced, finished=True)._paced_3453_runtime()
    machine = CourierMachine.__new__(CourierMachine)
    machine.dsp_bridge = None
    assert not machine._paced_3453_runtime()


def _bridge(profile):
    bridge = CourierDspBridge.__new__(CourierDspBridge)
    bridge.board3453 = SimpleNamespace(profile=profile)
    bridge.exchange = None
    bridge.sip = None
    bridge._sip_line = None
    bridge.dial_digits = "5551234"
    bridge.daa = CourierDaa("dial-tone")
    bridge.daa.seize("originate")
    bridge.is3453 = True
    bridge.asic_registers = {}
    bridge.asic_writes = Counter()
    return bridge


def test_dial_tone_lasts_until_the_supervisor_dials():
    bridge = _bridge(profile_3453b(BLANK_ROM))
    # Qualified by the model's own count, it is still the DSP's to hear.
    bridge.daa.observe(10 * 8000)
    assert bridge.daa.dial_tone_qualified and bridge._dsp_qualifies_dial_tone
    bridge._observe_asic_command(0x0016, 0x0000)
    assert bridge.daa.dial_tone_present
    bridge._observe_asic_command(DIAL_TONE_TAG, 0x0005)
    assert bridge.daa.operation == "dialing"
    assert not bridge.daa.dial_tone_present


def test_other_boards_keep_the_model_qualifying_dial_tone():
    profile = replace(profile_3453b(BLANK_ROM), dsp_qualifies_dial_tone=False)
    bridge = _bridge(profile)
    assert not bridge._dsp_qualifies_dial_tone
    bridge._observe_asic_command(DIAL_TONE_TAG, 0x0005)
    assert bridge.daa.operation == "originate"
    bridge.board3453 = None
    assert not bridge._dsp_qualifies_dial_tone


def _command(monkeypatch, *extra):
    monkeypatch.setattr("courier_emu.cli.load_image",
                        lambda *a, **kw: SimpleNamespace(
                            path="firmware.xmf",
                            dsp_program_segments=lambda: [(0x8000, b"")]))
    return _worker_command(build_parser().parse_args(["run", "firmware.xmf", *extra]))


def test_rom_and_clock_reach_the_worker(monkeypatch, tmp_path):
    rom = tmp_path / "rom.bin"
    rom.write_bytes(BLANK_ROM)
    command = _command(monkeypatch, "--with-dsp", "--dsp-rom", str(rom),
                       "--si3034-mclk", "3200000", "--daa-codec")
    assert command[command.index("--dsp-rom") + 1] == str(rom.resolve())
    assert command[command.index("--si3034-mclk") + 1] == "3200000"
    # The board's ATI7 says 0013.
    assert command[command.index("--daa-codec-revision") + 1] == str(0x13)
    plain = _command(monkeypatch, "--with-dsp")
    assert "--dsp-rom" not in plain and "--si3034-mclk" not in plain


def test_rom_without_the_dsp_is_refused(monkeypatch, tmp_path):
    with pytest.raises(ValueError, match="--with-dsp"):
        _command(monkeypatch, "--dsp-rom", str(tmp_path / "rom.bin"))
