# 3453B: run 2.1.x through the DSP ROM of the board

The emulator can run a 2.1.x image (for example, `docs/3453Bv2.1.1.zip`) as
a 3453B. The resident DSP code of 2.1.x loads through the on-chip ROM of the
board. We do not distribute that ROM. You must read it from a board and give
it to the emulator with `--dsp-rom`.

The 3453B model is a profile of `Board3453` (`profile_3453b` in
`courier_emu/board3453.py`). It is not a separate board class. The 3453C
behavior does not change. For the 3453C board, refer to
[3453C Si3034 serial codec](3453c-si3034-emulation.md).

## Run a 3453B

1. Read the on-chip DSP ROM from a 3453B board. The file must contain 8192
   little-endian words (16384 bytes).
2. Extract `3453Bv2.1.1.xmf` from `docs/3453Bv2.1.1.zip`.
3. Run the image with the DSP and the ROM:

   ```sh
   ./courier run 3453Bv2.1.1.xmf --dsp-rom ROM.bin --board-id 7 \
     --dip-preset default --tick-ms 5 --with-dsp --daa-codec \
     --frame-source dsp-xf --instructions 60000000 \
     --at ATX4DT5551234 --exchange --summary
   ```

The options are:

| Option | Function |
|---|---|
| `--dsp-rom PATH` | Selects the 3453B profile. It is necessary to use `--with-dsp`. The image must load its resident at 8000. |
| `--si3034-mclk HZ` | Sets the master clock of the Si3034. The default is 2880000. |
| `--daa-codec-revision` | With `--dsp-rom`, the default is 0013. The ATI7 report of a real 3453B shows 0013. |

> **CAUTION: DO NOT COMMIT OR SEND THE ROM FILE.** The ROM is not part of
> this project, and we cannot distribute it.

## The differences from the 3453C

The loader in the ROM of the 3453B uses the same protocol as the 3453C. Bit 8
of 57 signals a group, and the loader acknowledges it with 0100. Bit 9
signals the end. The differences are:

| Item | 3453C | 3453B |
|---|---|---|
| Host interface | DSP I/O 8057..805F | Memory-mapped 57..5B |
| ROM | `boot_rom.mask_rom_3453c()` | The file from `--dsp-rom` |
| Entry to the loader | Reset gets to F61 | The model jumps from 0DE5 to 0E1A |
| Pointer of the runtime loader | 7F62 | FF62 |
| Start of the runtime loader | INT2 | The main loop (serial frames wake it) |

On the board, reset gets to the loader through a BIO sequence at 0DE5/0E18.
The wiring of the board decides that sequence, and the model does not have
that wiring. Thus the model jumps to 0E1A after the ROM sets its registers.

## Two changes to the timing

Two shortcuts of the emulator stop the call path of 2.1.1. The profile
disables them:

- `supervisor_paced`: 2.1.1 paces the set-up messages to the DSP with the
  busy-wait at 5C0EF. The fast-delay hook made this wait shorter. Then the
  messages filled the 24-word mailbox ring at 02DC/02DE before the frame
  interrupt read it. The interrupt then read old ring words again and again,
  and one of them was a cold start (`0001`). After the resident loads, the
  model does not shorten this wait or the dial-tone wait at 5DBE7.
- `dsp_qualifies_dial_tone`: the DSP qualifies dial tone with its own
  call-progress detector. The DAA model counted five generated frames as
  qualified and then stopped the tone. Thus the DSP did not hear sufficient
  tone, and the supervisor reported NO DIAL TONE. Now the tone continues
  until the supervisor sends its first digit (tag 13).

## The codec sample rate

For call progress, 2.1.1 programs Fs = MCLK/400. With MCLK 2.88 MHz, Fs is
7200 Hz. At this rate, the exchange decodes the DTMF of the DSP as the dialed
number. At MCLK 3.2 MHz (8000 Hz) and 3.84 MHz (9600 Hz), the exchange
decodes incorrect digits. Thus the default stays at 2880000.

## Observed results

These results are from a ROM read from one 3453B board, with 2.1.1:

- The supervisor downloads the resident through the loader in the ROM
  (7544 groups). The checksum is correct.
- ATI7 shows supervisor and DSP 2.1.1 and DAA revision 0013.
- `ATX4DT5551234` qualifies dial tone. The tone stops at the first digit.
- With `--exchange`, the exchange decodes `5551234` and rings. In a longer
  run, the exchange also answers.
- A parameter sector is not necessary for these results. Without one, ATI7
  shows only the options HST, V32bis and V92.
- After the answer, the supervisor sends `5c:4006`. Then it does not send
  more messages.

The runtime loader of the resident (8138) is in the profile, but no call has
loaded an overlay through it.

## Tests

`tests/test_3453b_board.py` does not need firmware.
`tests/test_3453b_rom.py` runs the shipped 2.1.1 image. It needs a ROM.
Set `COURIER_3453B_DSP_ROM` to the path of the ROM file. If this variable
is not set, the test does not run.
