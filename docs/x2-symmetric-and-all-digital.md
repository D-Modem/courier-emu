# x2 Symmetric and V.90 All-Digital: where 64000 comes from

The result-code table of the Courier has `64000`, `64000/ARQ`, `64000/x2`,
`64000/ARQ/x2` and `64000/V90`, `64000/ARQ/V90` in all images from 2.1.1
through 2.3.33 ([pcm-x2-v90.md](pcm-x2-v90.md)).  64000 is not an analog PCM
rate.  The client cannot train to it on a subscriber loop.  Also, the
supervisor cannot request it.  The rate mask at `8fc9` has 15 bits, one for
each of the 15 analog rates of the x2 ladder (33333 … 57333), and 64000 is
not in that mask.
64000 is the rate of a **digital-to-digital** connection.  The mode that gets
this rate is not in this firmware.  It is in the server.

## The server has three x2 roles, not two

The Total Control HDM MIB (`TCM/BIN/SNMPMIBS/ALLMIBS/HDM.MIB` in
`docs/x2/tcmw551.zip`) and the object table of the Network Management Card
(`docs/x2/3Com Software.zip`) give the x2 mode bits as S76:

| bit | object | help text |
|---|---|---|
| S76.0 | `hdmScX2DisableClient` | "The modem can receive information at x2 speeds." |
| S76.1 | `hdmScX2DisableServer` | "The modem can distribute information at x2 speeds." |
| **S76.2** | `hdmScX2DIsableSymmetric` / `mdmScX2Symmetric` | **"requires both the server and client modem to send and receive information at the same x2 speed"** |
| S76.3 | - | x2 fallback to V.34 |
| S76.7 | `hdmScHighPowerConst` | x2 high-power constellation, legal only in some countries |

Thus, **x2 Symmetric is real.  It is a third x2 role, and it is a server
S-register bit (S76.2) that is enabled by default.**  It is PCM in *both*
directions at the same rate, up to the 64000 that the speed enums contain.
This rate is possible only when neither end has an analog local loop.

## V.90 has the same three, and names them

The same MIB continues at S81:

| object | S-bit | description in the MIB |
|---|---|---|
| `hdmScV90Analogue` | S81.4 | "the V.90 client (**APCM**) modulation" |
| `hdmScV90Digital` | S81.5 | "the V.90 server (**DPCM**) modulation" |
| `hdmScV90AllDigital` | **S81.6** | "the V.90 **symmetric** modulation (**DDPCM**)" |

The NMC table gives the last one the label "V.90 All Digital Mode (S81.6)".
Thus, the idea of the user is correct on two points.  The x2 symmetric mode
and the V.90 all-digital mode are the same idea.  Also, USR shipped the two
modes as server options, each with its own S-register bit.

## The RADIUS dictionary counts them as separate modulations

`dictnary` in `docs/x2/ne050303.zip` (NETServer) reports the trained
modulation for each call:

```
x2                23      v90Analogue     33
x2client          29      v90Digital      34
x2symmetric       30      v90AllDigital   35
piafs             31      v92             36
```

Also, `Initial-Connect-Speed` value 39 is `64000-BPS`.  The HiPer ARC MIB has
a call counter for each rate, `usrCipSpeedStatisticsSpeed64000`, "the number
of calls with speed of 64000".  If 64000 were only a string, this counter
would never increase.

## Where V.91 fits

ITU-T **V.91** (approved May 1999, still in force) is
"a digital modem operating at data signalling rates of up to 64 000 bit/s for
use on a 4-wire circuit switched connection and on leased point-to-point
4-wire digital circuits".  That is the standard form of the same
symmetric-64k idea.  But it is a *4-wire / leased-circuit* recommendation,
not a mode of V.90.  V.90 itself defines only the analog client half and the
digital server half.  DDPCM, as USR shipped it, is a vendor extension on the
PCM machinery of V.90.  It is not V.91.  The name V.91 does not occur in this
firmware or in the server archives.

## What this means for the Courier

The client image does not implement the two modes:

* `symmetric`, `all digital`, `DDPCM` and `V.91` occur in **no** Courier
  image (2.1.1, 2.2.05, 2.3.12/15/31/33, IDSDL302).
* The PCM option register of the Courier is S58, with bit 1 for x2 and bit 32
  for V.90 ([pcm-x2-v90.md](pcm-x2-v90.md)).  It has no equivalent of S76.2 or
  S81.6.  Its x2 setup makes one capability word and sends it as tag `70`.
  There is no second capability path for the digital side.
* The 64000 result codes are in the image because the **result-code table is
  shared across the product line**.  They are not there because a
  V.Everything can get 64000.  A Courier on an analog loop cannot get this
  rate.  It has a DAA and a codec, and that is the one analog conversion that
  the rate does not permit.

Thus, the emulator must keep 64000 as a code that it can report, but not put
it in the negotiable rate mask.  The firmware itself does the same.

## The server is not the same machine

The server side does not share the silicon of the Courier.  We measured the
archives in `docs/x2/`.  We counted the C5x `call`/`b` encodings (`80 7a`,
`80 79`), which occur very frequently in the DSP images of the Courier:

| image | `call` /KB | `b` /KB | what it is |
|---|---:|---:|---|
| `MAIN_2.3.31.XMF` (Courier) | 1.82 | 0.62 | 80C186EB supervisor + TI C5x DSP |
| `Ie030002.nac` (ISDN Courier) | 1.64 | 0.57 | same pair |
| `LE030303.NAC` (NETServer) | 0.01 | 0.02 | i386 + Ready Systems VRTX |
| `DP030105.NAC` (Dual T1/PRI) | 0.07 | 0.05 | i386 (`RTSCOPE I386`) + VRTX |
| `hd030512.dmf` (HiPer DSP) | 0.02 | 0.02 | PPC403, payload compressed |

The NETServer and T1/PRI NACs are i386 boards of the Livingston lineage.
They still have `Copyright 1989…1992 Livingston Enterprises` next to the USR
notice, and they have no datapump.  The HiPer DSP card is a PowerPC.  Its
`.dmf` starts with a PPC prologue (`9421 fff0 / 7c08 02a6 / 93e1 000c`).  Its
release notes print `!!-----> SDL2 for the PPC403 <-------!!` at the download
prompt.  They list the four images as "Boot Block, Board Manager, ACP, and
DSP".  We can read only the first of these images.  The remainder of the
`.dmf` is compressed at 7.94 bits/byte.  Thus, these archives do not show the
instruction set of the modem DSP.

But the supervisor lineage above the DSP *is* shared.  The speed enum of the
HDM MIB is the result-code table of the Courier, in the same order:

```
18 bps33333 … 32 bps57333, 33 bps64000,          <- the x2 block, 15 rates + 64000
34 bps28000 35 bps29333 36 bps30666 37 bps32000
38 bps34666 39 bps36000 40 bps38666 41 bps40000
42 bps58666 43 bps60000 44 bps61333 45 bps62666  <- exactly the V.90-only additions
```

That is the same partition that the flash of the Courier uses: x2 codes
first, then the V.90-only rates added in that order.  These are also the same
15 analog x2 rates that the mask at `8fc9` covers.  The rate tables and the
S-register/AT surface are common.  The processor and the datapump below them
are not common.
## The Courier I-modem is one of the server modems

The vendor documentation in `docs/` gives its name directly.  The Quad Modem
product reference (`24186500.PDF`, "Server Modems") gives the server side of
x2 as:

> Server modems send data to analog x2 client modems at speeds up to 56K.
> The following modems are examples of server modems: **Courier I-modem**,
> HiPer DSP, Quad Modem, MP I-modem.

About the Quad, it also says: "The Quad Modem does not support client mode".
Thus, these products have the server role.  They are not clients with a
server option.  The 1997 NETServer x2 release notes say the same.  They also
give the physical requirement.  The host end must be digital, "a channelized
T1, ISDN PRI, or ISDN BRI", and on the trunk side, with "ISDN PRI and BRI
lines automatically trunk-side".  A Courier I-modem is a BRI device.  Thus,
it *is* the digital end of the call.

The HiPer DSP reference (`24187300.PDF`) gives all of S76, as disable bits:

| S76 bit | value | disables |
|---:|---:|---|
| 0 | 1 | Client mode |
| 1 | 2 | Server mode |
| 2 | 4 | Symmetric mode |
| 3 | 8 | x2/V.90 fallback to V.34 |

Its `incompatibleX2modes` diagnostic gives the pairing rule directly:
"Either one modem must be a server and the other a client, **or both must be
symmetric**."  Thus, symmetric is a third role that the two ends both use.
It is not a variant of the client or of the server.  For this reason, it has
its own bit and its own `x2symmetric` modulation code in the RADIUS
dictionary.

Here is one correction to the section above, and a correction to that
correction.  The HiPer DSP text for `excessiveHFAttenuation` is: "Some
portion of the channeling is analog for x2 symmetric and V.90 all-digital
modes."  This does not say that the data path is partly analog.  The
**negotiation** is in the analog domain.  V.8 call indicate, the menu
exchange and then the INFO0/INFO1A sequences are audio-band signals.  The
channel carries them before the two ends change to PCM.  Symmetric and
all-digital modes also use this sequence.  Thus, high-frequency attenuation
on the path can stop the connection, also when the two ends have a digital
attachment.  That diagnostic is for this condition.

The image agrees.  The 403 has a full analog-negotiation report block at
`49f39`.  This block is different from all items in the analog builds:

```
49f39  Remote X2/V90 INFO0 is:
49f6b  Remote VFC/V34 INFO0 is :
49f9a  Main V34/X2/V90 INFO0 is:
49fc8  INFO0 is absent
49fde  V.8 octets Main  :
4a00a  V.8 octets Remote:
```

The block has the V.8 octets of the two sides, and INFO0 divided by scheme.
Also, `courier_emu.datapumps.v90_info1a_writer` finds the routine that makes
INFO1A.  Thus, the digital end of an x2 call uses the same audio-band V.8/INFO
opening as the analog end.  The data phase is different.

The claim to keep from the section above is the narrower one.  64000 is the
rate of the digital side.  The analog **client** Courier cannot get this rate,
because its DAA and codec are an analog conversion.

### The I-modem image says it in its own help text

`Ie030002.nac` is the one image in this tree that identifies itself as
`I-Modem`.  It replaces S58 fully.  Its help block is:

```
S58 x2 Mode and Remote Server Xmit
   1   x2
   2   server mode
   4   Force x2 A-law mode
   8   symmetric mode
  16   -6dbm constellation
  32   V.90
```

Compare this with S58 of the analog Courier, which is `1 x2`,
`2 BLER monitor`, `32 V.90`.  In that S58, bits 4, 8, 16, 64 and 128 are
present, but their text is blank.  Thus, on the I-modem the same register has
**server mode** and **symmetric mode** as named bits.  It has no client-mode
bit.  This agrees with the Quad Modem manual, which says "does not support
client mode" for the server-role products.  Bit 4 "Force x2 A-law mode" and
bit 16 "-6dbm constellation" are the server-side controls that the analog
build does not name.  Bit 16 is the `hdmScHighPowerConst` (S76.7) of the Total
Control MIB with a different name.

Its result codes agree.  In addition to the usual `.../x2` and `.../V90`
ladders, it has a `/DIGITAL` set: `56000/DIGITAL`, `56000/ARQ/DIGITAL`,
`64000/DIGITAL`, `64000/ARQ/DIGITAL`, and `300/DIGITAL` and higher.  It also
has `TURBO PPP`, `112000` and `128000` for bonded B channels.

One question about the I-modem image is still open: is the symmetric
(all-digital, DDPCM) role of V.90 also present?  S58 bit 8 has the name
"symmetric mode" below a heading that says x2.  Also, S81/S82 of the I-modem
are X.75 layer 2 and layer 3.  They are not the V.90 register of Total
Control.  We did not extract its DSP overlay set either.  The overlay-table
segment compares that the reader of this tree looks for are not in that
loader.  Thus, we did not yet do the comparison in
[isdn-vs-analog-dsp.md](isdn-vs-analog-dsp.md) on the real ISDN image.

### What the analog ID_SDL ROMs show

The images that this tree calls 302 and 403 are **analog** Courier
V.Everything ROMs with the ID_SDL extended-help build (supervisor dates
03/13/98 and 04/30/98).  They are not ISDN.  In addition to the standard
`MAIN_*.XMF` payloads, they have diagnostics.  These are the failure enum at
`1c246` (`Remote modem is not a Server`, `Multiple CODECs in channel`,
`Incompatible versions`, `Channel is x2-capable but feature not installed`)
and, in the 403 only, the negotiation report block at `49f39`.  These items
show a failed x2 call from the view of a client, and a V.Everything is a
client.  The x2 setup path itself is the same in all of them.  It is one
capability builder that agrees with the same 26-byte pattern at `8f43` (403),
`8eb3` (302), `25112` (2.1.1), `252c3` (2.2.05) and `218db` (2.3.31).  Each
builder has one `mov ax, 70` after it.

## The I-modem's DSP: seven images, and none of them is the client receiver

The overlay loader of the I-modem does not have the shape that the reader of
this tree expects.  It takes the index and masks it with `and ax, 0x000f`.
It multiplies by six and uses the result as an offset into a table at
`cs:d682`.  It gets the source segment from a *second* table at `cs:d6ca`,
indexed by `(index - 5) * 2` (`83 e3 0f / 80 eb 05 / d1 e3 / 2e 8e 87 ca d6`).
With `cs = 0xa400`, we can read the two tables clearly.  The start of each
row is zero, and each image has its own segment:

| idx | segment | file | words | loads at |
|---:|---|---|---:|---|
| 5 | `e869` | `a8690` | 4,670 | `8000` |
| 6 | `d0d6` | `90d60` | 13,909 | `a000` |
| 7 | `d7a1` | `97a10` | 5,173 | `b800` |
| 8 | `da28` | `9a280` | 2,436 | `9260` |
| 9 | `db59` | `9b590` | 3,215 | `b000` |
| 10 | `dceb` | `9ceb0` | 7,536 | `d100` |
| 11 | `e099` | `a0990` | **15,997** | `9260` |

There are seven images, but the analog Courier has four.  The images are
adjacent and fill the DSP region `90d60`-`aab0c`.  The load addresses are its
own, `a000`, `b800`, `9260`, `d100`.  They are not the `9d00`/`b000`/`dc00` of
the analog build.  The resident part has 4,670 words, but in the analog build
it has 26,080-30,170 words.  Thus, this DSP has a different organization, with
most of the code in the loadable images.

**Image 11 is the PCM image, and it is the only image that touches the PCM
parameter cells.**  This table counts the cells that the x2/V.90 setup path
writes:

| image | `fff3` | `fff4` | `3fff` | `fff7` |
|---|---:|---:|---:|---:|
| 5, 7, 9 | 0 | 0 | 0 | 0 |
| 6 | 0 | 0 | 0 | 1 |
| 8 | 0 | 0 | 0 | 1 |
| 10 | 0 | 0 | 0 | 5 |
| **11** | **6** | **4** | **1** | **8** |

Also, image 11 has 15,997 words, but the analog PCM overlay has 6,197 words.
Image 11 is **2.6 times the size**.

**None of the seven images is the analog client receiver.**  This table gives
the coverage against the analog 2.3.31 segments, with byte-exact runs of ≥12:

| I-modem image | vs analog resident | vs ov6 | vs ov7 | vs **ov8 (PCM)** |
|---|---:|---:|---:|---:|
| 5 (4,670 w) | 11.4% | 3.0% | 12.0% | **0.1%** |
| 6 (13,909 w) | 2.9% | 24.4% | 0.2% | **0.3%** |
| 7 (5,173 w) | 5.9% | 12.8% | 0.6% | **0.2%** |
| 8 (2,436 w) | 5.6% | 13.3% | 0.6% | **0.0%** |
| 9 (3,215 w) | 54.0% | 1.0% | 0.0% | **0.0%** |
| 10 (7,536 w) | 26.9% | 0.5% | 0.2% | **0.0%** |
| 11 (15,997 w) | 36.4% | 1.4% | 1.8% | **0.0%** |

Across all seven images, the longest run that is shared with the analog PCM
overlay is 14 bytes.  In other places, the same metric finds 24-54% and runs
of hundreds of bytes.  Thus, the metric is not too strict.  The PCM
*downstream receiver* of the analog build is not in the I-modem, and image 11
has a different function.

That is how "server and symmetric, no client" looks in the image.  A server
does not need the client receiver.  It needs a PCM sender.  Symmetric mode
needs the two halves at the same time.  This is a possible explanation of an
image that is 2.6 times the size of the image that it replaces.  But we must
disassemble image 11 before we can say this with certainty.
## Where V.90 all-digital sits in the standards

DDPCM was never standardised in this form.  V.90 itself defines only the
analog client half and the digital server half.  The symmetric case went to a
separate work item and became **V.91** (approved May 1999).  The scope of V.91
is "a 4-wire circuit switched connection and … leased point-to-point 4-wire
digital circuits".  It is not the 2-wire dial-up case that these modems used.
V.92 then went in the other direction.  It added upstream PCM at up to
48 kbit/s on the existing asymmetric arrangement, and did not add a symmetric
64k mode.  Thus, `x2 symmetric` and `V.90 all-digital` of USR are pre-standard
vendor modes.  They fill a gap that the ITU addressed only for 4-wire
circuits.  They kept their own S-register bits and their own RADIUS
modulation codes, because there was no recommendation to give them a name.

## What the other six images are

We identify each image by the location where the supervisor requests it, and
by the code that it agrees with.  The request variable is the byte at `e738`.
All the writers of this byte, and the pairing rule of the loader, give the
structure:

```
ae2cb  mov [e738], 6     ; taken when the first predicate passes
ae2e5  mov [e738], 7     ; taken when the second does
b1503  cmp al, 7 / jne / call / mov [e738], 8    ; requesting 7 also loads 8
b1655  mov [e730],1 ; mov [e738],0a ; call load ; mov [e738],0b ; call load
c84d8 …cb1ed  mov [e738], 9   - seven sites, all inside the `+F…` code
```

The table gives the coverage against the four segments of the 2.1.1 payload
(byte-exact runs of ≥12).  The first figure is the coverage.  The number after
it is the longest single run.

| image | words | @ | vs resident | vs ov6 V.34 | vs ov7 V.FC | vs ov8 PCM | what it is |
|---:|---:|---|---:|---:|---:|---:|---|
| 5 | 4,670 | `8000` | 19.3%/193 | 6.2%/193 | 0.5%/16 | 0.1%/12 | **resident** |
| 6 | 13,909 | `a000` | 2.6%/52 | **24.8%/186** | 9.7%/104 | 0.3%/14 | **V.34** |
| 7 | 5,173 | `b800` | 6.2%/64 | 13.0%/84 | **68.0%/1039** | 0.2%/12 | **V.FC** |
| 8 | 2,436 | `9260` | 19.1%/640 | 13.7%/104 | 43.4%/110 | 0.0%/0 | **V.FC companion** |
| 9 | 3,215 | `b000` | 54.2%/376 | 1.0%/36 | 0.9%/36 | 0.0%/0 | **fax** |
| 10 | 7,536 | `d100` | 27.7%/202 | 0.5%/64 | 0.4%/64 | 0.0%/0 | **PCM, part 1** |
| 11 | 15,997 | `9260` | 47.6%/770 | 1.4%/64 | 2.6%/65 | 0.0%/13 | **PCM, part 2** |

* **7 is V.FC without doubt.**  68% of it is byte-identical to the analog
  2.1.1 overlay 7, with one run of 1,039 bytes.  **6 is V.34**, because of its
  best match and its size.  Also, the chooser at `ae2cb`/`ae2e5` has the same
  two-predicate shape that the analog build uses to select V.34 or V.FC.
* **8 is the second half of V.FC**.  It is not an independent modulation.  The
  loader pairs it to 7, as the analog build pairs 8 to 6.
* **9 is fax.**  Seven sites request it, and all of them are in the Class 2
  code.  `+FHT:`, `+FHR:`, `+FCI:`, `+FIS:`, `+FTI:`, `+FCS:`, `+FPS:` and
  `+FET:` are all less than a few hundred bytes from the requests.  The 54%
  against the resident is shared helper bodies, not shared modulation.
* **10 and 11 are one program in two loads.**  The routine at `b1655` requests
  them one after the other.  A flag at `e730` keeps its value across the two
  loads.  The two images are adjacent: 11 covers `9260`-`d0dd` and 10 covers
  `d100`-`ef91`, 23,533 words together.

That last point is the structural difference from the analog Courier.  In the
analog Courier, PCM is overlay 8, with 6,197 words, *attached to* the V.34
core.  The loader gets a request for 6 and adds 8, and the PCM layer uses the
receiver of V.34.  Here, the PCM image has 23,533 words of its own.  It uses
the same program space that V.34 uses (`a000`-`d6a9`).  Thus, it is an
alternative to V.34, not an addition to it.  It is a complete datapump, almost
four times the size of the PCM overlay of the client, and it shares nothing
with that overlay.

> **Correction from the release-series comparison.**  Images 10 and 11 are
> not a second standalone datapump.  Together with the small I-modem
> resident, they make the resident-class program of the analogue Courier
> again.  The pair is older than x2.  The x2 addition is new PCM
> transmit/state-machine code in that split resident program.  See
> [Nine I-modem builds](imodem-firmware-timeline.md).

### Isolating the first x2 server and symmetric addition

The last pre-x2 build (`IM020009`, October 1996) and the first x2 build
(`IM020104`/`IE020104`, March 1997) give the exact limits of the new DSP code:

| image | pre-x2 words | first-x2 words | growth with x2 |
|---:|---:|---:|---:|
| 10 | 5,545 | 6,881 | **1,336** |
| 11 | 14,525 | 15,811 | **1,286** |
| combined | 20,070 | 22,692 | **2,622** |

The addition is divided almost equally across the load boundary.  The
supervisor always loads images 10 and 11 one after the other.  Thus, this is
one program.  It is not one image for server mode and a different image for
symmetric mode.

S58 bit 2 (server) and bit 8 (symmetric) also come together in the first x2
release.  Thus, binary presence alone cannot show the difference between the
two roles.  It also does not yet prove that either control gets to the DSP.
This is the trace that is necessary to show the difference:

```text
S58 stored byte, bit 2 / bit 8
    -> supervisor mailbox argument
    -> DSP parameter word in images 10 and 11
    -> one-way PCM transmit or two-way symmetric state machine
    -> equal-rate selection, including the 64,000 terminal case
```

Now, only the endpoints of that diagram are proved.  These are the S58 labels
and the growth of the paired DSP program in the x2 era.  The arrows between
them are the open reverse-engineering task.  Specially, a supervisor test of
either mask is not sufficient.  We must also follow its result into a mailbox
write and then to a consumer of a C5x data cell.

This also makes the 64,000 path narrower.  This rate is not in the x2 rate
mask of the analogue client, and the tag-`69` line-quality map cannot make
it.  For x2 symmetric, it must come from the server-side role/rate path above.
Transparent ISDN `/DIGITAL` calls are a separate path that does not need the
modem DSP.
### False lead closed: `9074` is legacy HST, not x2

An initial comparison seemed to find a new first-x2 bitmap at `ds:9074`.
Its consumers select levels 2 through 7 from masks `10h`, `08h`, `04h`, `20h`,
`40h`, and `80h`.  A parser fills it from a literal `HST/c0` record.  At
first, this looked like the remote-server transmit selector that S58 names.

The release comparison shows that this is not correct.  In `IM020009`, six
months before x2, the same `HST/c0` handler stores its two octets at
`9086`/`9087`, not at `9073`/`9074`.  The consumers of `9087` have the same
mask tests and the same level-selection logic.  The full block moved by
19 bytes because the RAM layout changed.  It is the parser for the legacy USR
**HST modulation**.  It is not an x2 host/DSP message.

This negative result is useful.  If a direct address is absent, that is not
evidence that a state variable is new across firmware releases.  Now, a
proposed x2 addition must also agree with code matching against `IM020009`
that accepts relocation.  The real server/symmetric trace must connect S58
bits 2 and 8 to the new code in DSP images 10 and 11.  The HST bitmap does
not help that proof.

### First server-control spine in the DSP

Now we can read the first-x2 overlay table without the later 3.00.02
addresses.  Its rows are byte counts and load addresses.  Its source-segment
table starts 0x48 bytes after the base of the row table.  These are the three
pieces that make the resident-class C5x program:

| image | source | bytes | words | C5x load range |
|---:|---:|---:|---:|---|
| 5 | `e005:0000` | `2322h` | 4,497 | `8000..9190` |
| 11 | `d84c:0000` | `7b86h` | 15,811 | `9194..cf56` |
| 10 | `d4ef:0000` | `35c2h` | 6,881 | `d000..eadf` |

Thus, we can follow pointers across the image boundaries, and we do not have
to compare the three blobs separately.  A dispatch table in image 5 points to
two adjacent entries in image 10:

```text
e11a: lacc #0000  -> e120
e11e: lacc #0100  -> e120

e120: sacb                  ; preserve which entry was selected
      lacc @7a
      and  #00c0
      sub  #00c0            ; classify host-supplied mode
      ...
      lamm @7d -> @70       ; import host/DSP parameter words
      lamm @7e -> @6e
      lamm @7f -> @6f
      lamm @7a
      orb  saved-entry-flag
      -> @60 and @6d        ; working mode words
```

The mode word that results is not passive.  Bits 5, 4, 2, 1 and 0 of `@60`
select different state paths.  Bit 8 in the saved/combined word selects
callback `e184` or the older callback `8b52`.  The initializer installs
function pointers `e65f/e67b` or `e692/e6a1`.  It also installs state
callbacks, which include `e2b1`, `e438`, `e4bc`, `e5e7`, `e60b`, `e61d` and
`e62c`.  Thus, the large new block `e185..e4cc` is a protocol engine that
callbacks control.  It is not a table or a payload that is not used.

This gives the middle of the necessary control path:

```text
supervisor-selected DSP entry (e11a or e11e)
    -> host parameter word @7a and imported @7d:@7f
    -> combined mode words @60/@6d
    -> role-dependent callback set
    -> staged engine e185..e4cc
```

We do not yet name two links, and this is intentional.  We must connect the
supervisor caller that selects `e11a` or `e11e` to S58 `02h`/`08h`.  Also, we
must classify the callbacks against V.8, INFO, Phase 3, Phase 4 and data
events that we can observe.  Now these are limited searches on this control
spine.  They are not searches of all seven images.

### Tags `70` and `71` are consecutive setup fields, not the two roles

> **Superseded in part.** The base of the dispatch table and the
> bit-numbering convention below are both incorrect.  See *The dispatch base
> is `882b`* at the end of this document for the parts that are correct and
> the parts that are not.

The host-command dispatch table of the small resident has 128 words and
starts at `8817`.  As on the analogue Courier, the received tag is the direct
index into this table.  The valid range is `00..7f`.  Thus, we can find the
two adjacent entries without a guess:

| host tag | table cell | handler | bit contributed to `@60` / `@6d` |
|---:|---:|---:|---:|
| `70` | `8887` | `e11e` | `0100` |
| `71` | `8888` | `e11a` | `0000` |

In the joined program, there are only two other references to these
handlers.  They are in the internal chooser at `e769..e779`.  This chooser
tests bit 0 of `@6f` and branches to the same pair (`e11a` when the bit is
set, `e11e` when it is clear).

The extra `0100` has an operational function.  It is not a status label.  The
two handlers merge it with host word `@7a` and copy the result to the two
working mode words.  Then, at `e166..e16b`, bit 8 selects the callback that is
installed in `@1a`:

```text
mode bit 8 clear  -> e184   ; new callback-driven x2 engine
mode bit 8 set    -> 8b52   ; older resident callback
```

It is easy to think that these are the server and symmetric commands.  But
the supervisor producers show that this is not correct.  `addca..ade10` makes
a capability/configuration word in `BX`, sends it as tag `70`, and returns.
`ade11..ade21` calculates the intersection of two rate masks, saves it at
`a7e3`, and sends that value as tag `71`.  The normal call-start paths at
`a97c2..a97dd` and `a99c1..a99dc` send the two tags, in that order.  They are
two fields of one setup transaction.  They are not roles that exclude each
other.  Bit `0100` still has the callback effect above.  But do not give it
the name "symmetric" because of that fact.
### The actual symmetric selector: S58 bit 8 makes both descriptors mode 8

The I-modem keeps S58 at supervisor byte `2800:9187`.  The complete named bit
set in executable code identifies it.  The code tests the same byte for
`01h`, `02h`, `04h`, and `08h`.  These agree with x2 enable, server mode,
forced A-law, and symmetric mode.  The symmetric test occurs in two parallel
builders of call records, at physical `5f649` and `6057c`.

The first path is a typical example.  Before the override, the builder has
made an asymmetric x2 record: byte `+7` is mode `0ah` and byte `+9` is 1.
When S58 bit 8 is set, the builder does this paired update:

```text
test byte es:[9187], 08h       ; S58 symmetric mode
jz   ordinary-asymmetric-path

mov  byte [primary + 9], 0
mov  byte [mirror  + 2], 0
mov  byte [primary + 7], 8
mov  byte [mirror  + 3], 8
```

The second builder at `6057c..605a4` makes the same four writes.  The two
structures are a primary call descriptor and the mirrored descriptor that
goes to the other side of the negotiation code.  The builder intentionally
keeps the role bytes and the modulation bytes the same in the two
structures.  Thus, the implementation of "both modems send and receive at the
same x2 speed" starts with two changes.  It replaces the usual directional x2
role (`+9 = 1`) with **no privileged direction** (`+9 = 0`).  It also selects
the same proprietary modulation mode, internal value 8, in the two
descriptors.

This evidence also has release limits.  The 45-byte block that contains that
S58-bit-8 override occurs one time in `IM020104`, the first x2 build.  It does
not occur in `IM020009`, the last pre-x2 build.  Thus, mode 8 here is the
executable I-modem implementation of x2 symmetric.  It is not the unrelated
result-code value 8 in the diagnostics of the analogue Courier.

Then, the rate agreement can use the two directional MP maximum-rate nibbles
that we recovered below.  The descriptor writes prove an equal role/mode.  But
we did not yet isolate the final write that makes the two MP rate nibbles
equal.  The MIB explicitly requires an equal rate.  Thus, our interpretation
is that the code uses the mutually acceptable ordinal for the two directions.
Ordinal 15 is the terminal case, 64,000 bit/s (`K = 48`, eight payload bits
for each 8-kHz PCM sample).  On an analogue path, the ceiling that comes from
the measurement prevents that ordinal.  Between two digital endpoints, there
is no analogue measurement clamp, so 15 is still available.

### The Quad image exposes the digital-server DSP hand-off

QF 6.0.3 is a better image to identify the server half.  We recovered its
overlay map, and it has the V.90 INFO0d builder of the digital modem.  The
important correction is that one bit does not represent "digital mode".  At
least two internal bits in DSP data word `039f` hold different parts of the
decision:

| DSP state | tested at | effect |
|---|---|---|
| `039f` bit 0 | `9535`, `957c`, `a01f` | build and transmit the 30-bit V.90 INFO0d body rather than the 17-bit INFO0a body |
| `039f` bit 7 | `a92f`, `aab3`, `aad9`, `aafb` | select the digital-server receive rules and enter the server-only overlay at `c800` |
| `ffd9` bit 8 | `c801`, `c81c`, `c870` | distinguish the two passes/substates inside that overlay |
| `ffd9` bit 9 | `c89e` | gate the transition out of its setup path |

These are DSP RAM bits, not ITU bit positions.  The first bit is the
advertised V.90 role.  The second bit changes the executable control flow.
Thus, it proves that the role gets to the datapump and does not stop in the
supervisor.

Now we know the join after INFO.  Shared code at `aaa4..aafe` receives a
framed bit stream and updates a CRC with polynomial `8408`.  When the
received CRC agrees, the usual path continues at `ab00`.  But `039f` bit 7
branches to `c86f`:

```text
aab3  lar   ar1, #039f
aab5  bit   7, *             ; choose server receive buffer/rules
...
aac9  xor   #8408            ; framed receive CRC
...
aaf7  lacl  @42
aaf8  xor   @24              ; received CRC agrees?
aaf9  bcnd  ab49, neq
aafb  lar   ar1, #039f
aafd  bit   7, *
aafe  bcnd  c86f, tc         ; valid server frame -> server overlay
```

`c86f` copies the negotiated working words into `0340`/`0341` and expands the
server tables.  At the end, it installs `c922` in `03cd`.  In all these
images, `03cd` is the phase callback/descriptor cell of the datapump.  Later,
a threshold test at `c8ce` changes the cell to `c90e`.  It also reports a
five-word status stream to the supervisor:

```text
c8b7  lar   ar1, #03cd
c8b9  bd    ab2e
c8bb  splk  *, #c922         ; install first server phase descriptor

c8ce  lar   ar1, #03c8
c8d0  cpl   *, #c423
c8d2  retc  ntc
c8d3  lar   ar1, #03cd
c8d5  retd
c8d6  splk  *, #c90e         ; advance the server phase descriptor

c8d8..c8e7 -> supervisor queue: 806c, 0000, 806d, 0600, 8074
```

The queue routine is resident `86cd`.  It writes each word to the ring at
`0bd0`.  Thus, the transition has the two necessary results: a new DSP phase
descriptor and a control-plane notification that we can observe.  The high
bit on `806c`, `806d` and `8074` identifies control/status words in this
mailbox stream.  We must still recover the exact supervisor names for tags
`6c`, `6d` and `74`.

The resident dispatcher at `c03d..c048` explains what those values are.  It
loads `03cd` and copies the next three program words into working cells
`03c8..03ca`.  It increases the script address by three, and dispatches
through the working callback.  Thus, `03cd` is a three-word phase-script
pointer.  It is not only a callback cell without a type:

```text
c03d  lacl  @4d              ; DP 7: data 03cd, current script pointer
c03e  bcnd  c047, eq
c040  sach  @4d              ; consume the pending pointer
c041  lar   ar1, #03c8       ; three working words
c043  rpt   #02
c044  tblr  *+
c045  add   #03
c046  sacl  @4b              ; next three-word record
c047  lacl  @48
c048  bacc                    ; run this record's callback
```

If we follow `c922` in three-word steps, the steps stop exactly at `c93a`.
The first word of `c93a` is `c423`.  `c423` is executable resident code that
reports status through `86cd`.  `c8ce` monitors working cell `03c8` for that
same value, and then does the `c922 -> c90e` change.  This proves that `c922`
is a finite server sub-script and that `c8ce` is its completion callback.

But this alone does **not** prove a Phase-4-to-data boundary.  A complete
cross-reference finds an earlier installer at `a180..a18a`.  Bit 15 of `039f`
selects `c67f`, and then bit 7 selects `c7dd` or `c90e`.  Thus, the
digital-server role installs `c90e` before the `c922` detour, and `c8ce` puts
back that enclosing server script.  If we call `c90e` a newly entered data
script, that is in contradiction with that earlier use.

This is the complete selector at `a180`:

| `039f` bit 15 | `039f` bit 7 | installed at `03cd` | present interpretation |
|---:|---:|---|---|
| 0 | either | `c67f` | non-PCM/default family; bit 7 is not consulted |
| 1 | 0 | `c7dd` | PCM analogue/client-side path |
| 1 | 1 | `c90e` | PCM digital-server path; its constants identify the V.90 sequence in this dual-protocol build |

`c922` is not a fourth peer in that selector.  The digital-server receive path
installs it later as a finite detour.  After the detour, `c90e` is put back.
Thus, the first candidate to examine for an alternative PCM sequence is
`c7dd`.  Before we can assign it specifically to x2, we must trace the
producer of `039f` bit 15 and compare an x2-only server build.

The nearby engine at `c93e` is still a strong candidate for a six-interval
PCM mapper.  It initializes six intervals and gets independent counts from
negotiated buffers.  It calls `c524`/`c99c`/`c9d2` many times, and returns to
common setup at `c565`.  We must still follow its actual enable edge.  Do not
infer it only because it is near the script table.

Thus, the call spine that the evidence supports is:

```text
supervisor mode/config command
    -> DSP RAM 039f bit 0: INFO0d field layout and 30-bit serializer
    -> DSP RAM 039f bit 7: digital-server datapump role
    -> shared framed INFO receive + CRC (aaa4..aafe)
    -> c800 server overlay (c86f)
    -> phase cell 03cd = c922
    -> finite server sub-script terminal callback c423 at c8ce
       + phase cell 03cd = c90e
       + mailbox status 6c/6d/74 to the supervisor
    -> enclosing server script resumes
```
### Decompiling the `c90e` / `c922` script bodies

We loaded the `c800` mode image of the Quad at its real DSP destination.
This removes an important ambiguity: these regions are not opaque encoded bit
fields.  They are descriptor streams.  They contain native callback addresses
between counts and parameters.  The callback words that are easy to see
include resident `c434`, `c4a6` and `c423`, and mode-local `c9ec`, `ca00`,
`c52e` and `cba0`.  If we follow those addresses, we get usual C5x code for
filter setup, mapper setup, table construction and terminal mailbox
notification.

The raw streams contain these count-sized values:

| script | values present | value at 8000 symbols/s |
|---|---|---|
| enclosing `c90e` | `0180`, `0080`, `0018`, `0012`, `000c`, `00c0` | 384, 128, 24, 18, 12, 192 symbols |
| finite detour `c922` | `0080`, `0018`, `0bb8`, `000c`, `01ff`, `0120`, `05dc` | 128, 24, 3000, 12, 511, 288, 1500 symbols |

`0180` is a very good indicator.  **384 symbols is exactly the length of
V.90 Sd**, which the standard specifies as 64 repetitions of a six-symbol
sequence.  It occurs in the enclosing digital-server script, together with a
call to the same resident `c434` waveform setup that the detour uses.  This is
the first direct numerical location of an Sd-sized interval in the recovered
server phase program.

The large `0bb8` and `05dc` quantities in `c922` are 375 ms and 187.5 ms at
8000 symbols/s.  Thus, the detour is training/timing code.  It is not a packed
rate message.  The final `c423` callback is still the terminal status
notification that we identified above.

### The V.90 interpretation, not yet an x2 result

These signal names and this order come specifically from V.90.  V.90
9.3.1.3 through 9.3.1.6 requires the digital transmitter to send, in this
order:

```text
Sd 384T -> Sd-bar 48T -> TRN1d >= 2040T -> repeated Jd -> Jd' 12T
          -> optional DIL -> enter Phase 4
```

The start of `c90e` has those distinguishing constants in the same order.
Its `0180` is the 384-symbol `Sd`.  The `0018` after it operates the packed
two-codeword output path for 24 iterations.  This gives 48 transmitted
symbols, that is `Sd-bar`.  `TRN1d` and `Jd` do not have useful fixed
table-length constants.  `TRN1d` has only a lower limit, and `Jd` repeats
until the receiver detects the S transition of the analogue modem.  Thus,
their callbacks are in the variable/repeating middle of the script.  The
literal `000c` after them is the fixed 12-symbol `Jd'` terminator.

The descriptor-driven step after it is the optional DIL.  Its length and its
Ucodes come from the received Ja, not from a constant in this table.
Specially, `N = 0` in Ja is the defined skip condition: the digital modem does
not transmit DIL.  Thus, the firmware probably implements this as a
zero-count completion in the callback.  It is probably not a branch that is
encoded directly in the linear `c90e` table.  We must still trace the Ja `N`
input to that callback.

The next fixed value is `00c0`, 192 symbols.  V.90 9.4.1.1 says that the first
digital-modem signal in Phase 4 is `Ri` for a minimum of exactly 192T.  Thus,
the constants strongly identify `c90e` as the V.90 digital-transmit programme
that continues from the end of Phase 3 into the start of Phase 4.

Do not automatically apply that attribution to x2.  `Qf060003` is a
dual-protocol x2/V.90 server build.  Thus, the V.90 sequence in it proves that
the image has a V.90D path.  It does not prove that x2 uses the same training
sequence.  Before we can apply any of these V.90 signal names to x2, a
normalized match against a pre-V.90 x2-only server image is necessary.

In that V.90 interpretation, the DSP installs `c922` at `c8b7..c8bb` only
after the framed receive path has done these steps:

1. It accepted a CRC-valid MP-family frame.
2. It copied its first two received MP words without change to
   `0340`/`0341`.
3. It expanded the negotiated mapper parameters.

In V.90, MP is a Phase 4 exchange, after `Ri`, `Ri-bar` and `TRN2d`.
Thus, no part of `c922` can be `Sd`, `Sd-bar`, `TRN1d`, `Jd`, `Jd'`, or DIL.
It is the post-MP Phase 4 tail: MP/MP' acknowledgement completion, `Ed`,
`B1d`, and the mapper hand-off to data mode.  Thus, its `0bb8` and `05dc`
values are timeouts/guard intervals in that tail.  They are not Phase 3
training lengths.  When its terminal `c423` record runs, `c8ce` puts back
`c90e`, which is the enclosing programme that it interrupted.

Thus, the evidence supports these V.90 waveform labels for this path:

| signal | recovered location | basis |
|---|---|---|
| `Sd` | `c90e`, `0180` stage | exact 384T length and correct ordering |
| `Sd-bar` | following `0018` stage | 24 packed two-symbol iterations = 48T |
| `TRN1d` | variable middle of `c90e` | follows `Sd-bar`; minimum/duration is runtime-controlled |
| `Jd` | repeating middle of `c90e` | MP-family framed generator, terminated by received S |
| `Jd'` | `c90e` literal `000c` stage | exact 12T termination sequence |
| DIL | descriptor-driven stage after `Jd'` | received Ja supplies the parameters; `N = 0` suppresses transmission |
| `Ri` | `c90e` literal `00c0` stage | exact Phase 4 opening minimum of 192T |
| post-MP Phase 4 tail | `c922` | installed only after valid received MP and mapper expansion |

For the V.90 path, the remaining task at the callback level is narrower.
Attach each variable middle callback to the `TRN1d` generator or to the
repeating `Jd` serializer.  Also, divide the `c922` tail precisely into MP',
`Ed`, and `B1d`.  The phase location and the fixed-duration signals do not
depend on that last naming step.  The separate x2 task is to check if an
x2-only server build has an equivalent script or a proprietary alternative.

This changes the remaining reverse-engineering task.  It is not "find a
hidden scalar wire field".  It is "label each descriptor callback and its
duration".  But there must still be a rate representation that can be
decoded, because the peer must recover the same mapper configuration.  The
representation is probably structural: the six interval
constellation/cardinality choices.  Thus, its inverse is the number of
payload bits assigned across one six-symbol frame, `K`, followed by
`rate = K * 8000 / 6`.  Specially, the entry points at `c9ec` and `ca00` go
into the server-specific mapper and training constructors.  Their inputs come
from `0340`/`0341`.  These inputs are probably the location that encodes the
selected codeword set, and thus the effective PCM rate.

### The compact descriptor is received MP, not a five-bit x2 rate

The server overlay copies two selected descriptor words into data `0340` and
`0341`.  A later unpacker at `c8a5` extracts this slice from the first word:

```text
lacl  [0340]
bsar  2
and   #001f
```

It was easy to call `0340[2:6]` the compact x2 PCM-rate code.  But a
cross-generation check shows that this identification is not correct.  The
same receive copy and the same consumers occur in the 1995 `SDL_CS3`
V.34-only overlay.  Also, `a4fc..a504` in the x2-only image shows the origin
directly.  After a valid MP CRC, the DSP copies the first two words of the MP
receive buffer `ff48` without change to `0340` and `0341`.

The MP writer in the V.34-only image masks `03fc`.  Its standard field
construction identifies the layout.  In the first DSP word:

| DSP bits | transmitted MP bits | field |
|---|---|---|
| `9:6` | `20:23` (bit order reversed in the word) | maximum rate, call-to-answer |
| `5:2` | `24:27` (bit order reversed in the word) | maximum rate, answer-to-call |

Thus, the five-bit read crosses the boundary between two usual four-bit V.34
fields.  It is not one wire field.  The routine at `a340..a356` that x2 added
calculates a minimum for the selected direction.  It writes the result back
into this same eight-bit MP region.  This proves that the x2 negotiation uses
the two directional MP rate nibbles again.

The complete x2 result ladder forces the proprietary value mapping.  There
are exactly sixteen entries, which include the digital-only endpoint.  Thus,
they fill a four-bit ordinal without a gap:

| code | nominal rate | six-symbol `K` |
|---:|---:|---:|
| 0 | 33333 | 25 |
| 1 | 37333 | 28 |
| 2 | 41333 | 31 |
| 3..14 | 42666..57333 | 32..43 |
| 15 | 64000 | 48 |

Thus, for the measured analogue range, the conversion is
`MP_code = measurement_index - 7`.  Local indices `10..21` become codes
`3..14`.  Code 15 is the natural name for the all-digital 64 kbit/s case.
Codes 0..2 are the three fixed fallback rates that the measurement clamp
cannot make.  With the ordered sixteen-entry firmware table, this mapping is
structurally unique.  But a captured MP exchange is still the ideal
independent confirmation at the wire level.

Separately, the measurement on the receiver side makes local indices 10
through 21.  These decode without another table as:

```text
K = index + 22
rate = K * 8000 / 6
```

This gives 42,666 2/3 through 57,333 1/3 bit/s.  This is the reversible rate
representation that the earlier field search did not find.

Do not put that local index directly into MP.  Values 16 through 21 do not
fit in either four-bit wire field.  Thus, there is a translation or an
ordinal selection between the measurement result and the MP writer.

The routine around it expands six records of eight words each from a table
of six source pointers.  Thus, the compact rate/geometry descriptor does not
directly list all six mapper constellations.  It selects parameters, and the
DSP uses them to make six interval-specific records.  V.90 CP gives that same
result explicitly with six four-bit constellation-index fields.

These are the other fields that we proved:

* `0340[13:14]`, which is changed into a geometry/count parameter.
* `0341[14:15]`, which is changed into a second parameter.
* `0341[0]`, which controls a mode-dependent branch.

We must still give them their exact x2 wire names.  But they are independent
of the five-bit rate index.

Now, the missing part is narrow.  Identify the resident mailbox handlers that
set `039f` bits 0 and 7.  Map their controller commands back to S76/S81.
Then follow the enable edge into the `c93e` mapper.  For V.90, `c922` is now
in the post-MP Phase 4 path.  For x2, the remaining problem of protocol
attribution is to compare these scripts with an x2-only server build.  Do not
assign the V.90 names `Sd`, `Sd-bar`, `TRN1d`, `Jd`, `Jd'` and DIL to x2 by
analogy.
## The x2-only phase path: do not start from `c90e`

To reconstruct x2 itself, the decisive image is the pre-V.90
`sdl6-x2.exe`.  Its PCM overlay has its own phase callback cell `@2f`.
Direct installers select this sequence of handlers:

| installer | handler installed in `@2f` |
|---|---|
| `e739` | `eceb` |
| `e868` | `ed0b` |
| `e8f3` | `ed40` |
| `e9ab` | `ed83` |
| `eb84` | `ed8f` |
| `eda5` | `eecd` |

This is an x2-only state machine.  Thus, we do not need an inference from
V.90 signal names.  We already know two parts.  `eceb` calls the six-bit
fixed-GPC generator `ed2e` if a condition is true.  `ed0b` uses the related
stream through `8c94`, which is the resident descrambler of the x2-only build.
`ed40` does a six-entry cyclic update (`ed7d..ed82` is the interval pattern
`0,2,1,1,2,0`).  `ed83`/`ed8f` share the later `ef0f`, `ef3f`, `eedf`
processing path.  At the end, `eecd` processes received state again and again
until a threshold test passes.  Then it calls the common transition routines
at `b4b3` and `831e`.

The next x2-only task is to map the writes that install these six handlers to
the INFO/modulation-parameter events.  Also, we must find which transitions
the usual asymmetric x2 uses and which transitions S58 symmetric mode uses.
We keep the QF `c90e` table only as a later V.90 comparison.  It is not the
start point to name x2 phases.

### False lead: `032a` and `cbb4` predate x2

The March 1997 `IM020104` DSP routine at `cbb4` starts with the same
structural fixed-GPC recurrence as `ed2e` of the client:

```text
cbb4  lacc   @7a
cbb5  bsar   5
cbb6  xor    @7a
cbb7  cmpl
cbb8  and    @21       ; caller-supplied mask
cbba  lacc   @7d, 7
cbbb  or     @79
cbbd  lacc16 @79
cbbe  adds   @7a
cbbf  lt     @22       ; caller-supplied width
cbc0  satl
```

The small client generator is different.  This routine then immediately uses
the generated value to select PCM tables (`0460` and the tables after it).
It combines the selected codeword with interval/mapping state, and makes the
transmit sample.

The installer at `bbe0..bbf0` selects it through the transmit callback cell
`@2f`.  State `@2a = 0` goes to `caca`, which installs `cb66`.  States 1 or 2
install `cbb4`, and then dispatch through a state table at `cabd + @2a`.
Other table cases install `cc02`, `cc26`, or `cb98`.  This gives a known
transmit sub-state machine:

```text
cb66 / cb98 / cbb4 / cc02 / cc26
```

But it is **not specific to x2**.  The October 1996 `IM020009` build has the
same machinery six months before x2.  In `IM020104`, these items move almost
uniformly by `+001ah` words:

* Handlers `ba99`, `ba9f` and `bc7d` move to `bab3`, `bab9` and `bc97`.
* Selector table `caa3` moves to `cabd`.
* Installer `bbd0` moves to `bbea`.
* Generator/mapper `cb9a` moves to `cbb4`.

The command semantics and the state ranges do not change.  Thus, this is
inherited resident transmit/mapping infrastructure.  It alone is not
sufficient to call it the x2 server transmitter.

### Inherited working-state glossary

The `@xx` notation in the C5x disassembly is a **direct-page offset**.  It is
not an absolute data address.  In the server PCM routines in this section, DP
is 6.  Thus, the related names expand as follows:

| shorthand | absolute cell | recovered use |
|---|---:|---|
| `@21` | `0321` | GPC output mask used by `cbb4` |
| `@22` | `0322` | GPC width/multiplier used by `cbb4`; bit 0 also selects one of two following mapper paths |
| `@2a` | `032a` | PCM transmit submode index; selects the callback and a jump-table entry |
| `@2f` | `032f` | current per-sample transmit callback |
| `@79` | `0379` | high part of the 23-bit GPC history/state |
| `@7a` | `037a` | low part of the 23-bit GPC history/state |
| `@7d` | `037d` | newly generated, masked GPC value |

This page qualification is important.  A `sacl @2a` after `ldp #007` writes
`03aa`.  It does not write this `032a` state.  A cross-reference search
without the page qualification mixes unrelated cells from several data pages.

We can show that `032a` is a selector and not a duration.  At `bbe0`, the code
tests it to select `cb66` or `cbb4`.  At `bbec`, it is the index into the
table that starts at `cabd`.  The cases of the table install `cb66`, `cb98`,
`cbb4`, `cc02`, or `cc26` in `032f`, and select related mapper tables and
parameters.  Supervisor/DSP dispatch code at `bab3..babe` accepts an input
index below 6, adds 6, and stores values 6 through 11 into `032a`.  This shows
that the same cell also identifies later PCM submodes that an external source
selects.  We must still get the semantic names of all cases from their
producers.  We do not yet have evidence to call `032a` a rate, a phase number,
or a Ja field.

A local phase counter does not increase `032a`.  Three DSP mailbox-command
handlers from the resident dispatch table at `8817` replace its value:

| mailbox tag | handler | accepted argument | value written to `032a` |
|---:|---:|---:|---:|
| `4bh` | `bab9` | `0..5` | argument + 6 (`6..11`) |
| `4dh` | `bab3` | `0..5` | argument (`0..5`) |
| `55h` | `bc97` | `0..12` | argument (`0..12`) |

The table addresses prove the tags: `8862 - 8817 = 4b`, `8864 - 8817 = 4d`,
and `886c - 8817 = 55`.  Handlers `bab3` and `bab9` validate the incoming DSP
argument in `@7a`.  Then they use an absolute `smmr ...,#032a` or a DP-6
store.  Handler `bc97` also rejects arguments 13 and higher.  Then it copies
the argument to `032a` and schedules its continuation.

The same commands are already in `IM020009`.  Its dispatch table starts at
`8911`, where tags `4b`, `4d`, and `55` select `ba9f`, `ba99`, and `bc7d`.
The I-modem supervisor has 56 literal calls to its usual DSP-mailbox sender.
A scan of these calls finds no literal `4b`, `4d`, or `55`.  Thus, if they
have an active producer, it is indirect or it uses a table.  More
importantly, none of this is the addition of the x2 era.

Thus, the x2 trace must stay on code that is not in `IM020009`.  This code is
the new `e185..e4cc` callback engine that combined mode bit 8 selects, and
its new initializers and supervisor inputs.  x2 can use `032a/cbb4` again
downstream.  But `032a/cbb4` cannot identify the proprietary training stages
of x2 or give their order.

### The proved supervisor-to-x2-DSP bit bridge

> **Superseded in part.** The base of the dispatch table and the
> bit-numbering convention below are both incorrect.  See *The dispatch base
> is `882b`* at the end of this document for the parts that are correct and
> the parts that are not.

The shared machinery does have a use that is specific to x2.  But the
discriminator is the mode word that tag `70` carries, not `032a`.  The
supervisor builder at `addca..ade10` edits the active capability word, which
comes from S58, before it sends tag `70`:

```text
S58 server bit 02h set     -> clear payload bit 12 (`and bh,efh`)
S58 symmetric bit 08h set  -> clear payload bit 11 (`and bh,f7h`)
```

DSP tag-`70` handler `e11e` adds bit 8.  Then common handler `e120` merges
the received word and copies it to the two working mode words `@60` and
`@6d`.  This gives the executable relationship that we wanted:

```text
supervisor x2/server/symmetric configuration
    -> tag 70 payload bits 12/11
    -> DSP mode @60/@6d bits 12/11
    -> branches inside the new x2-era engine
```

The consumers are direct.  The code tests true bit 12 as C5x `bit 3` at `e556`
and `e56f`.  When bit 12 is set, the engine goes to `e574`, reports status
`8058`, and installs a legacy callback pair into `039a/039b`.  Server mode
clears bit 12, and then the engine bypasses that path at `e585`.  The code
tests true bit 11 as C5x `bit 4` at `e14f` and `e61f`.  Symmetric mode clears
bit 11.  This causes `e14f` to branch directly to the alternative setup at
`e172`.  Thus, it does not install the `e2b1/e438/e4bc` asymmetric callback
chain at `e152..e170`.  The later `e61f` test applies the same bit again at
the common completion/transition point.

Thus, the code alone now proves the first role split:

| configuration | DSP mode bit | immediate engine effect |
|---|---:|---|
| ordinary/non-server | bit 12 remains set | take `e574` legacy-side callback setup |
| x2 server | bit 12 cleared | bypass `e574` through `e585` |
| ordinary asymmetric | bit 11 remains set | install `e2b1/e438/e4bc` chain |
| x2 symmetric | bit 11 cleared | skip that chain and enter `e172` alternative setup |

The remaining work is to name the signal operations that the two callback
chains do.  Also, we must find where they join on the inherited sample
mapper.  That trace, and not the inherited `032a` values, will give the x2
training sequence.
### `e172` is a mode-family initializer, not a transmitted signal

The code goes to `e172` when mode bit 11 is clear.  This includes the
symmetric selection above.  `e172` is a short dispatcher on the three high
mode bits.  As in other locations, C5x `bit` operands are complemented bit
codes: `bit 2`, `bit 1`, and `bit 0` test true bits 13, 14, and 15.

```text
e172  test @60 true bit 13 -> if set, e60b
e175  test @60 true bit 14 -> if set, call e822
e178                         then enter e61d
e17a  otherwise alter the bit-15 selector and derive @63/@64
e180                         enter e5e7
```

The destinations show its function:

* `e60b` installs callbacks `e4ca` and `e4f0`.  It installs `e5b8` in two
  working callback cells and initializes `@63/@64` to `07d0h`.  Then it joins
  `e61d`.
* `e822` does a much larger banked-state initialization.  It installs
  table/callback pointers, and then joins the same path.
* `e5e7` is the common width/state initializer.  It selects a 7-bit or 8-bit
  mask (`007fh` or `00ffh`) and initializes the related width to 7 or 8.  It
  clears state cells and installs resident callback `84af`.

Thus, the temporary name of `e172` is `x2_mode_family_init`.  It uses mode
bits 13--15 to select which x2 engine setup to do.  It does not itself make
training symbols.

One line above needs a correction.  `e17a` is `xpl @60, #0001`, which toggles
true bit **0**.  This is the low symbol-rate/carrier bit named below.  It is
not the bit-15 selector that the `bit 0, @60` after it tests.  The toggle and
the test are two different bits that are adjacent in the listing.

### Every producer of mode bits 8 and 13--15, from the one sender

> **Superseded in part.** The base of the dispatch table and the
> bit-numbering convention below are both incorrect.  See *The dispatch base
> is `882b`* at the end of this document for the parts that are correct and
> the parts that are not.

The remaining question is: which of the three arms does a symmetric call
take?  To answer it, we read all of the tag-`70` payload builder, not only
its two S58 edits.  `IM020104` has exactly one `mov ax, 70`, at `ade03`.
Thus, `addca..ade10` and the `ada3c` at its start are the complete producer.

`ada3c` makes the payload from the start:

```text
ada3e  al = ~S54 (917a), then al >>= 1        ; S-bits are disables
ada45  for i in 0..4: if al bit i: bl |= cs:[dabc + i]
       table dabc = 01 02 18 60 84
ada5b  S56 (917c) bit 1 clear -> or bx, 0100  ; TX level deviation enabled
ada66  S56 (917c) bit 5 clear -> or bx, 2000  ; V.34+ enabled
```

We have evidence for the location of the S-register block.  We do not assume
it.  `9146` is the escape character.  The code compares it at `a0cf9` against
the counter that trips at three.  The code multiplies `914b` by 100 at `a596e`
and `914d` by 10 at `a598c`.  These are S2, S7 and S9 in their documented
units, with a 10 ms tick.  Thus, S0 is at `9144`.  This puts S54 at `917a`,
S56 at `917c` and **S58 at `917e`**.  This is the byte that `addca` tests for
`01/02/04/08`, and it confirms the bit names that this document gives S58
from the MIB.

Thus, the low byte of the payload is the usual V.34 symbol-rate/carrier mask.
The table entries overlap, and each rate has a pair of a low and a high
carrier.  This also identifies the two high-bit producers:

| payload bit | set when | consumer |
|---:|---|---|
| 0..7 | S54 symbol rates, inverted through `dabc` | `@60` bits 0..7, the state paths at `e14c`/`e395`/`e542` |
| 8 | S56 bit 1 clear (TX level deviation) | merged with the `0100` tag-`70` handler adds |
| 9 | S58 bit 2 set (force A-law) | `or bx, 0200` at `addd8` |
| 10 | S58 bit 4 set | `or bx, 0400`; `bit 5, @60` at `e14c` -> `e62c` |
| 11, 12 | always, then cleared for symmetric / server | `e14f`, `e556` |
| **13** | **S56 bit 5 clear (V.34+ enabled)** | **`e172` arm 1 -> `e60b`** |
| 14, 15 | **never** | `e172` arms 2 and 3 |

Thus, the arm is not a symmetric decision.  The edit of symmetric mode is
`and bh, f7h` followed by `and bx, 3fffh`, and bits 14 and 15 were already
clear.  Nothing in `ada3c` or `addca` can set them.  In the engine, the only
writes to `@60` are `e14a`, `e15f` (`or 0200`), `e17a` (`xor 0001`) and the
`apl/opl` pairs at `e395..e55d`.  None of them touch bits 13--15.  The
`3fff` mask is defensive.

These are the three direct results:

* **A symmetric call takes arm 1, `e60b`,** when V.34+ is enabled, and this is
  the default.  If V.34+ is disabled, the call goes to arm 3.  Arm 1 installs
  `e4ca`/`e4f0`, puts `e5b8` in the two working callback cells, sets `@63/@64`
  to `07d0h`, and calls `e5e7` from `e61d`.
* **Arm 2 cannot be reached in this build.**  Only `e176` calls `e822` in the
  joined program, and bit 14 has no producer.  Thus, the large banked-state
  initializer is dead code, or it waits for a sender that `IM020104` does not
  have.
* **`e5e7` always selects eight bits.**  Its width choice is `bit 0, @60`,
  true bit 15.  When this bit is set, it gives mask `007fh` and width 7.  When
  it is clear, it gives `00ffh` and width 8.  The build can only make the
  clear case.  Eight payload bits at the 8 kHz PCM rate is 64,000 bit/s.  This
  is the same terminal ordinal that the MP rate field gets to, but from the
  datapump side.

Now, the remaining unknown for `e172` is narrow: what selects seven-bit
operation, if no shipping producer does?  There are three locations to
examine: a second tag, a later build, or a field of `@7d:@7f` imported at
`e141..e146`.  We have now excluded the first location.  `IM020104`,
`IE020104`, `IE020202`, `IE020405`, `IM020406`, `IE020706` and `Ie030002` each
have exactly one tag-`70` sender.  All seven have the same `and f9ff / or 0200 /
or 1800 / or 0400 / and 3fff` edit set.  No I-modem build, from the first x2
release to the V.90 era, sets bit 14 or bit 15.

### The firmware names its own S-register bits

For S54, S56 and S58, no inference was necessary.  The on-line help text that
the `AT$` screens print is in the image, at `ba130..ba420`.  It gives the bits
by value.

```text
S54  1 2400 / 2 2743 / 4 2800 / 8 3000 / 16 3200 / 32 3429 symbol rate
     64 V.8 Call Indicate / 128 V.8 Mode
S56  1 Non linear coding / 2 TX level deviation / 4 Pre-emphasis /
     8 Pre-coding / 16 Shaping / 32 V34+ / 64 V.34 / 128 V.FC
S58  x2 Mode and Remote Server Xmit:
     1 x2 / 2 server mode / 4 Force x2 A-law mode / 8 symetric mode /
     16 -6dbm constellation
S67  Misc. ISDN Configuration:
     1 Enable V.110 in Automode / 2 Fix Connection Rate for Digital Calls /
     4 Connect at 64K (else 56K) / 8 AT&T 5ESS Custom: Route Analog to
     Data Port / 16 Enable Data Link Delay
```

This confirms the byte assignments from the S0 = `9144` anchor exactly.  S54,
S56 and S58 are two bytes apart at `917a`, `917c`, `917e`.  It also gives
names to two payload bits that this document did not name.  Bit 13 is **V34+
enabled**.  Bit 10, the `or bx, 0400` from S58 `10h`, is the **-6 dBm
constellation**.  Its consumer is `bit 5, @60` at `e14c`, which branches to
`e62c`.

It also shows that **S58 is a DSP register only.**  Exactly five instructions
read its five bits: `add95`, `addd1`, `adde0`, `addeb`, `addf5`.  All of them
are in the tag-`70` builder.  x2 enable, server, A-law, symmetric and
constellation power get to the datapump through that one word.  They do not
touch other parts of the supervisor.
### Correction: the mode-8 descriptor override is S67, not S58

This makes a correction to the section "S58 bit 8 makes both descriptors mode
8" above necessary.  The byte that those builders test is `2800:9187`.
`9187` is nine bytes after S58, so it is **S67**.  Other code in the same task
also reads S67 relative to DS.  Thus, the two views are one array.  They are
not two registers that have the same offset by chance.  S67 bit `08h` is
"AT&T 5ESS Custom: Route Analog to Data Port".  Thus, `5f649` and `6057c`
change a call descriptor for 5ESS analog-to-data-port routing, not for x2
symmetric.  The four writes and the release limits are still correct
observations.  The register attribution is not correct.

This does not change the symmetric evidence that is really important,
because that evidence never used that site.  S58 `08h` at `addf5` clears
payload bit 11, and DSP `e14f` branches on it.

### What a symmetric 56000/56000 connection would be

> **Superseded in part.** The base of the dispatch table and the
> bit-numbering convention below are both incorrect.  See *The dispatch base
> is `882b`* at the end of this document for the parts that are correct and
> the parts that are not.

This is important to examine, because 56000 is exactly seven bits at 8 kHz.
Thus, it is easy to think that the `e5e7` width is the robbed-bit case.  The
firmware has three separate 56k mechanisms, and they are not the same.

**The x2 rate ladder already contains 56000, at full eight-bit width.**  The
rates are `K * 8000/6`, that is `K` bits for each six-sample frame.  Thus,
56000 is `K = 42`, MP ordinal 13, and 64000 is `K = 48`, ordinal 15.  In a
symmetric call at 56000/56000, the two directional MP nibbles both carry 13.
The datapump still uses eight-bit codewords.  The six-symbol frame mapper
decreases the average to seven bits for each sample.  This does not need mode
bit 15, and the `a340..a356` directional minimum already makes the two nibbles
equal.

**The ISDN 56k restriction is a bearer setting that never gets to the DSP.**
The code reads S67 bit 4, "Connect at 64K (else 56K)", at `7d57d`, `7d651` and
`7d70e`.  Each time, this is in call setup, and each time it is paired with
S67 bit 2, "Fix Connection Rate for Digital Calls".  The tag-`70` builder does
not read S67.  That is the path of the `56000/DIGITAL` result code: rate
adaption in the ISDN front end.  This agrees with the finding of this
document that the ISDN modes are not in the DSP.

**Mode bit 15 is the third mechanism.  It is a restriction of the alphabet,
not a rate.**  It sets the codeword mask to `007fh` and the width `@02` to 7.
`@02` is the bit count that the resident packer at `83c9` compares with `@04`
while it shifts octets together.  With seven-bit width, the eighth bit of each
sample cannot be used.  This is a channel that can carry only seven bits,
which is what a really restricted 56k digital path is.  It is different from
a clean channel that operates at a lower rate.  The hardware supports it, but
no shipping producer selects it.

Thus, this is the correct statement.  In this firmware, a 56000/56000
symmetric connection is ordinal 13 on a 64k-clean bearer.  The seven-bit
datapump mode for a restricted bearer was built, but it was not connected.

You can reproduce the two spaces from the archive with
[imodem_x2_map.py](../tools/imodem_x2_map.py):

```bash
python tools/imodem_x2_map.py dsp e172 e186
python tools/imodem_x2_map.py sup ada3c ade12
```

## ISDN is 4-wire

This is important to say, because it closes the V.91 question.  A BRI
B-channel is a 4-wire class circuit.  It has a separate path for each
direction, it is full duplex, and it has no hybrid and no echo to cancel.  It
is also circuit switched.  That is exactly the scope of V.91: "a 4-wire
circuit switched connection".  Thus, the symmetric mode of the I-modem does
not do something that V.91 does not cover.  It does the function that V.91
described later.  It did this two years before the approval of V.91 (May
1999), when there was no recommendation to cite.  For this reason, it shipped
as an S58 bit with a vendor name.

## The ISDN modes are not in the DSP

It is important to check this and not to assume it, because the seven images
are the full story.  When we sort them by file offset, they fill
`90d60`-`aab0c` from end to end.  The gaps are 0, 2, 6, 6, 6 and 8 bytes,
which is only paragraph alignment.

```
idx  6  090d60-097a0a      idx 10  09ceb0-0a0990   (gap 2)
idx  7  097a10-09a27a  (6) idx 11  0a0990-0a868a   (gap 0)
idx  8  09a280-09b588  (6) idx  5  0a8690-0aab0c   (gap 6)
idx  9  09b590-09ceae  (8)
```

There are 52,936 words, with no space left over.  The segment table of the
loader at `cs:d6ca` covers exactly indices 5 to 11.  Thus, there is no eighth
image in a different location.  Also, analog-modem code requests each of the
seven images: the V.34/V.FC chooser at `ae2cb`/`ae2e5`, the Class 2 fax
handlers, and the routine that loads the PCM pair.  There is no
`mov [e738], n` in the V.110/V.120/X.75 paths.

The content agrees.  V.110 is bit-stuffing into 80-bit frames.  V.120/X.75
are HDLC.  These are framing and rate adaption, not modulation.  None of the
seven images has an HDLC CRC table.  The CCITT polynomial `1021` occurs one
time in image 6 and one time in image 8.  `8408` occurs two times in 6 and two
times in 11, which is noise at these sizes.  `7e7e` never occurs.  The board
is a 386 board with an ISDN front end and two 16550s
([isdn.py](../courier_emu/isdn.py)).  On it, a B-channel that carries V.120 or
X.75 needs a serial controller, not a datapump.

Thus, the division is clear.  The DSP does the **analog** work: V.34, V.FC
and fax.  It also has the one digital-side datapump that really needs a
datapump: the PCM image that sends x2 into the B channel.  The `/DIGITAL`
result codes (`300/DIGITAL` through `64000/DIGITAL`, and `112000`/`128000` for
bonded channels) are the rate-adapted and clear-channel ISDN calls.  These
calls never get to the DSP.

## No G.711 tables, in either family

We tested this, because a digital-side datapump seems to need a G.711 table.
We searched the full I-modem DSP payload (`90d60`-`aab0c`) for the G.711
decode table in codeword order.  We searched for µ-law and A-law, as signed
words and as magnitudes, at shifts 0 through 4.  The first table entry occurs
a maximum of two times in the payload, and no site continues into the table.
The best in-order agreement is **zero** of the first 32 entries.  The same
search on the DSP regions of the analog payloads (2.1.1 and 2.3.31) also finds
nothing.

There is also no arithmetic ladder.  A search for constant-step runs with the
G.711 step sizes (8, 16 … 2048) finds eight runs in the full payload.  All of
them are in image 6, and none has the doubling-per-segment structure of a
companding table.  The usual companding constants are not concentrated in a
location either.  `0055`, `0084`, `00d5` occur 0-2 times in each image, the
same as in the analog images.

This is not a surprise when we say it correctly.  A PCM datapump does not
convert between companded and linear values.  It **works in codeword space**.
The transmitter selects the octet to send from a constellation of permitted
codewords.  The receiver decides which codeword it was.  This needs a table of
*which* codewords, not a converter.  Then S58 bit 4, "Force x2 A-law mode",
selects a different permitted set, not a different conversion.  The sample
path of the analog side agrees.  `courier_emu.datapumps` calls the routine
`PCM_SAMPLE_PATH` (`819d`), and says that it "assembles a sample from two
8-bit codewords".  Thus, the DSP gets octet pairs, not linear samples.

Thus, the conversion that this board needs is in hardware on the PCM highway.
The item to look for in image 11 is the constellation table, not a G.711
codec.
## Found it: G.711 is computed, not tabulated, and only the I-modem has it

This section has two corrections and one answer.

**The answer.** The I-modem resident has a complete G.711 codec for the two
directions and the two laws, at `81b8`-`8215`, immediately before its sample
paths.  First, the expander:

```
81b8: bit   4, *              ; which law?
81b9: bcnd  81d4, ntc         ;   ntc -> the µ-law copy below
81bb: bit   8, *              ; sign bit -> TC
81bc: lacc  *, 12
81bd: xor   #00055000         ; A-LAW: the 0x55 toggle
81bf: and   #0007f000         ; magnitude
81c1: sach  @7d               ; exponent (segment)
   …
81cb: add   #00010800         ; hidden bit
81cd: sach  @7e, 5            ; mantissa
81ce: lt    @7d
81cf: lact  @7e               ; mantissa << exponent
81d0: xc    1, ntc / neg      ; apply sign

81d4: bit   8, *
81d5: lacc  *, 12
81d6: cmpl                    ; µ-LAW: the inversion
81d7: and   #0007f000
81d9: sach  @7d               ; exponent
81db: add   #00010800         ; hidden bit
81dd: sach  @7e, 5            ; mantissa
81de: lt    @7d / lact @7e
81e0: sub   #21               ; µ-law's bias - 0x84 at this scale
81e1: xc    1, ntc / neg
```

`xor #55`/`cmpl` is exactly the pair that makes the two laws different, and
only µ-law has the bias subtraction.  This is textbook G.711, as
exponent-and-mantissa and not as a lookup.  The compressor comes after it.
It also has the two laws, and it uses `norm` to find the exponent:

```
81ec: clrc ovm ; lar ar1,#07 ; rpt #06 ; norm *-    ; exponent search
   …  sar ar1, @7d ; add16 @7d ; retd
81fb: xor  #00055000                                ; A-law
8203: clrc ovm ; lar ar1,#07 ; rpt #06 ; norm *-
   …  sar ar1, @7d ; retd ; add16 @7d
820f: cmpl                                          ; µ-law
```

Also, the law is a runtime choice: `bit 4, *` at the top.  This is S58 bit 4,
"Force x2 A-law mode", sent down to the DSP.

**It is in the I-modem only.**  The A-law toggle `xor #00055000` occurs two
times in the I-modem resident (`81bd` in the expander, `81fb` in the
compressor).  It occurs **zero times** in the analog Courier residents, 2.1.1
and 2.3.31.  Those two residents are behind a TLC320AC01 that gives them
linear samples.  Their ISRs at `81ad`, `81e8`, `8203` are only
`lamm @20 ; sacl *`.  The I-modem needs the codec because its analog
datapumps (V.34, V.FC, fax) operate on a B channel that carries companded
octets.  This is as expected.

**Correction.** The section above describes the routine at `8374` as "a
shift by a stored exponent … the segment-and-mantissa method".  But this
routine is not companding.  Its shift counts come from `@76`/`@77`, and
`83a3`-`83a5` sets the two counts to a constant `0x18`:

```
839f: lacc #03cf ; samm @74 ; samm @75     ; two buffer pointers
83a3: lacl #18   ; samm @76 ; samm @77     ; two shift counts, both 24
```

Thus, `sath ; satl` there is a fixed 24-bit right shift, that is the top byte
of a 32-bit accumulator.  `and #00ff ; add @7c, 8` packs two of those into one
16-bit word.  That is the *linear* two-samples-per-word path, not a codec.
The codec is the separate routine at `81b8`.  The earlier claim, that there
was no companding in the DSP, was not correct.  There is no *table*, and that
is a different thing.

## The dispatch base is `882b`, and the bit numbers were double-converted

The sections above have two mechanical errors.  Executable code and the C5x
manual settle the two errors.  Together, they move the mode word of the x2
engine to a different pair of host commands.

### The host-command table starts at `882b`, not `8817`

The receive path of the resident is at `851c`:

```text
851f  in   @7d, #005e        ; tag
8521  in   @7a, #005f        ; payload, one 16-bit port read
852f  lacl @7d
8530  sub  #75
8531  retc gt                ; reject tag > 75h
8532  add  #88a0
8534  tblr @7c               ; table[tag] = (tag - 75h) + 88a0h
8536  cala
```

The code never reverses the subtraction.  Thus, the base is
`88a0 - 75 = 882b`, and the table has exactly `76h` entries for tags
`00..75`.  The `add` gives the location of its own last row.  `8817..882a` is
a signed curve (`0038 0027 0017 0008 fff9 …`), not addresses.

Three independent checks agree, and each of them fails on `8817`:

* Tags `1c` and `1d` go to `a05d` and `a062`.  These are two adjacent
  handlers, and each calculates `@7a * 5` into adjacent cells.  Their senders
  at `aa09a` pass a byte in `bl`: `[9161]` and S9 at `[914d]`.  This is
  exactly a timer that gets a new scale.  On the old base, tag `1c` goes to
  `834a`, which ignores its argument.
* Tags `5c` and `5d` go to `e11e` and `e11a`.  Their senders at `a9cac` and
  `a98bf` both end with `or bl, (es:[0ce0:b5b9] & 3) << 6`.  `e120` starts
  with `lacc @7a / and #00c0 / sub #c0`.  This is the same two-bit field, in
  the same two bit positions.
* Tag `70` goes to `91a1`, which masks the payload with `3fffh`.  These are
  the same two unused top bits that the symmetric edit of the supervisor
  clears.

### The `bit` operand is already the true bit

`spru056d` gives BIT as `(dma bit at bit address (15 - bit code)) -> TC`, and
[c5x_disasm.py](../tools/c5x_disasm.py) prints `15 - (base & 15)`.  Thus, the
number in the listing **is** the bit of the word.  The "complemented bit
codes" rule above converts a second time and gives the raw code again.  If we
read it directly, the engine tests only bits 0--9 and 15 of `@60`/`@6d`.  All
the writes to `@60` in the engine (`opl #0200`, `xpl #0001`, `apl #fdff/fffd/
fffe`, `and #0006`) are in that same low range.

### So tag `70` is the capability word, and `5c`/`5d` are the mode word

`91a1` stores the tag-`70` payload, masked to `3fffh`, into DSP cell `ffdb`,
and sets bit 15 of `ffd9`.  `91ae` stores tag `71` into `ffda`.  The code
reads `ffdb` at `927f`.  This routine selects `ffdb` or `ffdc` on `039f`
bit 12 and writes the word into the `fef0` work area, which is a
transmit-side capability structure.  That is the INFO0 capability word that
[x2-v90-protocol-selection.md](x2-v90-protocol-selection.md) already gets
from S54/S56/S58.  Here, we get it from the receive end.

**What is still correct.**  The S-register decode does not change.  These
items are still correct:

* The builder at `ada3c`/`addca` is the only tag-`70` sender in all seven
  builds.
* S54, S56, S58 are at `917a`, `917c`, `917e`.
* The help text gives the names of their bits.
* Exactly five instructions read S58.

The destination changes.  Those bits are the **declared capability word**,
not the mode word of the engine.  Thus, "symmetric clears payload bit 11,
which `e14f` tests" is not correct.  `e14f` tests bit 4 of a word that comes
from a different source.

**Where the mode word comes from.**  The code makes `@60`/`@6d` from the
tag-`5c` and tag-`5d` payloads.  Their builders read the call descriptor, not
S-registers.  This is the tag-`5c` builder at `a9bc0..a9cac`:

```text
a9bf8  descriptor mode byte = 8   -> leave without sending
a9c1d  mode byte = 0ah -> ax = 0, [a416] = 1
a9c25  mode byte = 9   -> ax = 0, [a416] = 3
a9c2d  otherwise       -> ax = 2 | (descriptor byte +3 << 8), [a416] = 2
a9c4f  descriptor byte +1 nonzero -> or ax, 1
a9c5d  S67 bit 2 set (Fix Connection Rate for Digital Calls):
           and ax, fffeh
           S67 bit 4 clear (56K, not 64K) -> or ax, 1
       S67 bit 2 clear:
           unless [a416] = 2 or [a410] = 3 -> or ax, 4
```

### Which answers the 56000 question properly

The seven-bit datapump mode is connected.  The earlier section got its
conclusion from the incorrect tag.  The chain is short, and each link is an
instruction:

```text
S67 bit 4 clear = "Connect at 56K"
    -> tag-5c payload bit 0            (a9c81: or ax, 1)
    -> @60 bit 0                       (e120: lamm @7a / orb / sacl @60)
    -> e5e7 selects mask 007fh, width @02 = 7
    -> 7 bits x 8 kHz = 56000
```

The other consumer of `e5e7` agrees: `e17c` doubles `@63/@64` when bit 0 is
**clear**, which is the 64K case.  Thus, a restricted 56k digital bearer
really decreases the datapump to a seven-bit alphabet.  The eight-bit
alphabet is the 64K bearer.  This is what the `56000/DIGITAL` and
`64000/DIGITAL` result codes identify.  The 56000 of the x2 ladder (`K = 42`,
MP ordinal 13, eight-bit codewords in a six-symbol frame) is still a separate
mechanism for analogue paths.  The two mechanisms exist, and they are not the
same 56000.

For the same reason, the three arms of `e172` are live:

* Bit 2 selects `e60b`.  It is set for descriptor modes `0ah` and `9` on a
  rate that is not fixed.
* Bit 1 selects `e822`.  It is set for the `ax = 2` family, that is all
  descriptor modes that are not `0ah` or `9`.
* Bit 0, the 56K bit, then selects the width in the fall-through arm.
### The -6 dBm constellation

S58 bit `10h`, "-6dbm constellation", sets capability-word bit 10.  This bit
goes to `ffdb` and into the transmitted INFO0 word.  The server-side
equivalent is in `HDM.MIB` as `hdmScHighPowerConst`, S76.7: "used to
enable/disable the X2 high-power constellation.  This object is only valid in
countries, where it is legal."

There is no 0 dBm constellation.  The string `dbm` occurs one time in the full
I-modem image, in that one help line.  The analogue Couriers do not have the
option.  Their only `-dBm` strings are the level displays and the S16/S17
transmit-level registers.  It is a single boolean.

### The help text is tokenized, and the tokens set the polarity

`-6` is below zero, so "high power" seems to be in the opposite direction.
Thus, the reference point is important.  It is not 0 dBm, and the firmware
itself says this when we decode the help strings.  In these strings, bytes
above `7f` are dictionary tokens, and two of them give the sense of each bit
line.  `ed` is `= `, **`bd` is `Disable` and `ee` is `Enable`**.  We can
check this against registers that have bits with independent documentation:

```text
S15  1 = Disable High-Freq EQ      S27  4 = Disable V32
S15 16 = Disable MNP Level 4       S27 32 = Disable V.42
S34  8 = Enable V23 Fallback       S53  1 = Enable Dial Security
```

Thus, this is the full text of S58:

```text
S58  1 = Disable x2                4 = Force x2 A-law mode
     2 = Disable server mode      16 = Enable -6dbm constellation
     8 = Disable symetric mode
```

There are three disables, one force and one **enable**.  The enable is the
only bit of the five that is opt-in.  Three independent indications agree on
the sense:

* The bit is *Enable*, and when you set it, it *sets* capability bit 10
  (`addd8`).  The disable bits *clear* their capability bits (`addf2`,
  `addfc`).  You select this constellation, and you deselect the others.
* The same bit on the server is `hdmScHighPowerConst`, S76.7, "the X2
  **high-power** constellation ... only valid in countries, where it is
  legal".
* An opt-in with a country restriction is permission to transmit *more*
  power, not less.

Thus, the `-6` is measured against the regulatory ceiling on the transmit
power of the digital end, which is below `-6` dBm.  It is not measured against
0 dBm, because no PSTN downstream would permit 0 dBm.  These images do not
give the exact default figure, so this document does not give one.

This also corrects the polarity in the S58 table above.  Bits 1, 2 and 8 are
*disables*.  Thus, capability bits 11 and 12 are cleared when symmetric and
server are **disabled**, and they carry the advertisement when these modes
are on.

### Half-dB steps are real, and Table 15/V.90 is the scale

We confirmed this from the Recommendation, not from these images.  Table
15/V.90, "Limits for the average power calculation", has the index "Maximum
digital modem transmit power, dBm0".  It goes from **-0.5 to -16 dBm0 in
0.5 dB steps**.  Each row gives a squared amplitude limit, from `(15124)^2`
down to `(2540)^2`.  Thus, V.90 resolves digital-side transmit power to half
a decibel.

There are two results for the `-6` question.  The two agree with the
Enable/Disable reading above.

**The scale is dBm0 and its ceiling is -0.5.**  0 dBm0 is not the standard
power.  It is not a permitted value, because the table stops half a decibel
before it.  The ladder goes down from there, so each real operating point is
negative.  Thus, a bit with the name "-6dbm" identifies a row in the upper
third of that ladder.  It is not an attenuation from a 0 dBm norm.

**-6 against the usual -12 is exactly an increase of 6 dB.**  The two are
rows in this table, twelve steps apart.  `(8028)^2` against `(4024)^2` is the
factor of four in power that 6 dB gives.  That is the shape of the feature
that the server MIB calls high-power and restricts by country.

**The table itself is not in these images.**  We searched ten client builds
(`IM010501` through `Ie030002`, and the 4.03 Courier ROM) and ten server
images (`QF060003`, `QR060103`, `NM040103`, the HiPer DSP and NETServer
payloads) for it.  There is no run of even three consecutive rows in table
order at either word alignment.  The squared limits do not occur in the
encodings that we tried: 32-bit little-endian or big-endian, at either
alignment.  Isolated matches on single amplitudes occur at the rate that
chance predicts.  They also occur in `IM020009`, which is six months older
than x2.  This agrees with expectations.  The limit applies to the
transmitter of the *digital* modem.  x2 shipped two years before the
Recommendation, and a client never needs the table.

## What V.90 added to the same firmware

We read two axes from the eight I-modem images in this tree.  We sorted the
images by the date in their archives, not by version number.  The numbering
is not monotonic: `IE020706` (April 1998) is older than `IE020405` (August
1998).

### The AT surface: x2 cost five bits, V.90 cost one

[imodem_help.py](../tools/imodem_help.py) decodes the built-in help screens.
They are tokenized.  A length-prefixed word dictionary is immediately before
the text, and it ends directly against `ff`.  Thus, its 96 entries put the
first token at `a0`.  This gives `bd = Disable`, `ee = Enable`,
`ed = " = "` and `cf = Reserved`.  This is the Enable/Disable reading above,
but this time without inference.

S58 across the lineage:

| date | image | S58 |
|---|---|---|
| 1996-10-31 | `IM020009` | absent |
| 1997-02-12 | `IM010501` | absent |
| 1997-03-04 | `IE020104` | 1 Disable x2, 2 Disable server mode, 4 Force x2 A-law mode, 8 Disable symetric mode, 16 Enable -6dbm constellation |
| 1997-12-07 | `IE020202` | as above, "symetric" spelled correctly |
| 1998-04-03 | `IE020706` | **+ 32 Disable V.90** |
| 1998-08-20 | `IE020405` | same six |
| 1998-09-24 | `IM020406` | same six |
| - | `Ie030002` | same six |

Thus, all of the user-visible surface of x2 is five bits of one register.
These bits came together in March 1997.  The surface of V.90 is a **single
more bit in the same register**.  It is a disable, so V.90 is on by default.
The firmware handles V.90 as a different mode of the x2 feature, not as a
subsystem next to it.  All other changes between these builds are ISDN
wording and V.110/V.120 options.

### The DSP surface: V.90 brings one new command, tag `72`

`IM020104` and `IE020202` have no tag-`72` sender.  All V.90-era builds have
one.  A predicate controls it.  This predicate does an AND of S58 bit `20h`
clear with the same environment checks that the x2 predicate uses.

In `IE020706`, the code reads the payload directly from an S-register:

```text
b44c6  S58 bit 20h set (Disable V.90) -> give up
b44f6  bl = 6
b44f8  if 6 <= S70 <= 15h: bl = S70
b450a  bx |= 0b70h
b450e  send tag 72
```

The help text of that build gives the name of that register:
**`S70 Power Level for V.90`**.  There are sixteen usable steps, `6..15h`, on
a scale that the Recommendation resolves to half a decibel.

### The knob was taken away again

`S70` is "Power Level for V.90" in `IE020706` and **`Reserved` in all other
images**.  `IE020405` and `IM020406` mark it reserved, and `Ie030002` has no
S70 heading.  But the code still reads the register.  In `IE020405` (S58 at
`d1b2`, so S70 at `d1be`):

```text
b29b1  bx = [e6c0]                  ; the country-profile record
b29b5  al = cs:[bx + 71h]           ; that country's own value
b29ba  ah = S70
b29be  if S70 > 10h -> keep al      ; out of range, fall back to the country
b29c3  if S70 <  al -> keep al      ; below the country's value, clamp up to it
b29c7  else al = S70
b29cb  ((n - 1) * 2 | 1) << 4 | 0a06h  -> tag 72
```

Note the direction.  `jb` keeps the country byte when S70 is **below** it.
Thus, the country value is a **lower limit** on the index, and `10h` is the
upper limit.  The result is `clamp(S70, country, 16)`, not a ceiling.

Thus, between April and August 1998, the V.90 transmit power stopped being a
free number.  It became a clamp between a value for each country and 16.  The
range of S70 decreased from 21 to 16, and the help text no longer gave its
name.  The command encoding changed at the same time: `0b70h | n` became
`((n-1)*2|1) << 4 | 0a06h`.

That is the clearest x2/V.90 contrast in the full tree.  It is at exactly the
same location as Table 15/V.90.  x2 controls the power of the digital end with
**one boolean**.  The only documented constraint on it is "legal only in some
countries".  V.90 controls the power with a **numeric level on a half-dB
ladder**.  This firmware first made that level available to the user, and
then clamped it for each country.
### The country table

The clamp reads a record in a 26-entry country profile at `cs:c482`, with
`cs = a400`.  The far calls into that segment at `a400:e971` and
`a400:e9ab` fix this value.  Each record has `72h` bytes.  The country name is
in ASCII at `+0` and ends with `!`.  The V.90 level byte is at `+71h`, which
is the last byte of the record.  In `IE020405`:

| value at `+71h` | countries |
|---:|---|
| **6** | **UK, France** |
| 12 | US/Canada, Japan, Finland, Sweden, Norway, Switzerland, Netherlands, South Africa, Italy, New Zealand, Czech Republic, Belgium, Denmark, Australia, Germany, International, Austria, Ireland, Spain, Portugual, South Korea, Taiwan, Signapore, Hong Kong |

Twenty-four countries have the same value, and exactly two are different.
That is all of the geographic variation in this register.

**These images do not show what the numbers mean in dB.**  The arithmetic
above is certain.  The country byte is the value to which the index is
clamped *up*, and 16 is the maximum.  A lower limit on the index is a
regulatory clamp only if a larger index gives a quieter transmitter.  That
is: "you can always attenuate more, and your country gives the minimum
attenuation".  With that interpretation, UK and France are the two countries
that can transmit louder than the other twenty-four, by the value of six
index steps.

If a step is the half decibel that Table 15/V.90 uses, six steps is 3 dB.
Then the two values are `-6.0` and `-3.0` dBm0.  This is a point to note, not
a conclusion.  `-6` is also the number in the "-6dbm constellation" of the x2
register.  Thus, either the x2 option names the level that later became the
usual level of V.90, or this is only chance.  To find the answer, we need the
DSP side of tag `72`.  For this, we must recover the overlay map for a
V.90-era build.  This is the same work that
[imodem_x2_map.py](../tools/imodem_x2_map.py) already did for `IM020104`, but
on a different image.

## What builds up the x2 transmitter

Now we can follow the callbacks of the engine from end to end, because the
resident gives names to the cells into which they are installed.

### The per-sample dispatcher

`80e2..80f2` in the resident is the sample-rate service:

```text
80e2  ar1 = 0889
80e5  bldd @1b, #088d        ; a8 form: load @1b from [088d]
80e7  bldd @1a, #088c        ; load @1a from [088c]
80e9  ar1 = 0888
80eb  lacl @1a / calad       ; call the first callback with ar1 = 0888
80ef  ar1 = 0889
80f1  lacl @1b / cala        ; call the second with ar1 = 0889
```

`8108..8119` is the same for a second context, `088e/088f` with `088a/088b`.
The two BLDD encodings have opposite directions, and that is the difference
between a fetch and an install.  `a8` loads the register from the named cell,
and `a9` stores it there.  Thus, `e64b..e65d`, which use the `a9` form, are
the installers, and `80e5` is the consumer.

The code enters the first callback with `ar1 = 0888`, and this callback ends
with `sacl *`.  The code enters the second callback with `ar1 = 0889`, and
this callback starts with `lacl *`.  Thus, the code fixes the direction of
each callback, and we do not assume it: **`0888` is the transmit sample cell
and `0889` is the receive sample cell.**

### The transmit chain

`e65f` is the transmit callback that `e120` installs:

```text
e65f  sar ar1, @7d                 ; save the sample-cell pointer
e660  call 83c4                    ; get the next codeword
e662  lacl @00 / and @01           ; mask to the width - 00ff or 007f
e665  bit 9, @60 -> cc 8faa        ; scramble
e669  ar1 = ffd9; bit 15 -> cc e7e7 ; reverse the octet
e671  ldp #1fe / sacl @01          ; codeword -> ff01
e673  @02 -> ff0c                  ; width alongside it
e679  lacl @00 / sacl *            ; and into the transmit sample cell 0888
```

We can identify each stage:

* **`83c4` is the source.**  It tests `[006f]` bit 2, then dispatches through
  `@06`, which `e5e7` initializes to `83c9`.  `83c9`, `8439` and `8457` are one
  small state machine.  It collects bits into `@00`, and compares the count
  `@04` with **`@02`, the width**.  This is the same cell that the 7/8-bit
  selection writes.  Thus, the width has a real function.  It is the loop
  limit that sets how many payload bits become one PCM codeword.
* **`8faa` is the transmit scrambler.**  Its state is `@58/@59`, which at DP 6
  is `[0358]:[0359]`.  This is exactly the transmitter state that
  [x2-scramblers.md](x2-scramblers.md) recovered and executed against the
  4.03 ROM.  The `8fe1` of the receive path uses `@1e/@1f` =
  `[031e]:[031f]`, which is the receiver state in that document.  The two
  documents join here.
* **`e7e7` is an octet bit-reversal.**  It puts `lacl #07` into the repeat
  counter.  Then `rol`/`rorb` shift ACC and ACCB in opposite directions,
  followed by `and #00ff`.  Bit 15 of `ffd9` controls it.  The tag-`70`
  handler `91a1` sets this bit when the capability word arrives.  Thus, the
  same command that carries the capability word selects the bit order on the
  wire.
* **`ff01`/`ff0c`** are on data page `1fe`.  This is the `ff00` peripheral
  window that this DSP also accesses through `ar1` for `ffd9`/`ffdb`.  The
  codeword and its width go out together.

The receive callback `e67b` is the mirror of this chain.  It reads `*` from
`0889`, masks with `@21`, and calls `8fe1`.  Then it calls `847e`, which
shifts each `@22`-bit codeword into `@24` and writes full octets into the
buffer at `@27`.  This is the inverse of the assembly that `83c9` does.

### The training source is a different callback in the same slot

`e60b`, the first arm of `e172`, writes `e4ca`/`e4f0` into `@1a`/`@1b`.
`e4ca` does the same width arithmetic (`@04` against `@02`).  But it does not
get its bits from a source.  It makes them from the constant `7eh`, shifted
by `@04` and OR-ed with `@05`.  Thus, the slot that usually carries user data
carries a fixed pattern.  The arm selection at `e172` is the choice between a
data transmitter and a pattern transmitter.  A training phase needs this, and
the `@63/@64 = 07d0h` timers count it.

## Is V.90's transmitter different?  Almost not at all

We can test this without recovering a second overlay map.  We count
instruction signatures that contain no absolute addresses, because these
signatures are not changed by relocation.  Full routines are changed by
relocation.  If we copy `e65f` or `8faa` byte-for-byte from `IM020104`, we do
not find them in other images, also not in the x2-only `IE020202`.  Thus, we
must compare address-free fragments.

| signature | IM0104 | IE0104 | IE0202 | IE0706 | IE0405 | IM0406 | Ie0002 |
|---|--:|--:|--:|--:|--:|--:|--:|
| octet reverse `rol/rorb/rol/and #00ff` | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| TX scrambler `bsar 5 / xor @59` | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| RX scrambler `bsar 5 / xor @1f` | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| `bldd @1a, #088c` (load callback) | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| `bldd #088c, @1a` (install) | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| `splk @21, #00ff` / `#007f` | 3 / 1 | 3 / 1 | 3 / 1 | 3 / 1 | 3 / 1 | 3 / 1 | 3 / 1 |
| **`ffd9` references** | 24 | 24 | 25 | **37** | 37 | 37 | 35 |

The datapath is the same datapath.  The scrambler recurrences, the octet
reversal, the callback-slot protocol and the receive-side width pair occur in
the same numbers in all builds, from the first x2 release to the V.90
release.  V.90 did not replace the item that this document traced.

### What V.90 does add: four bits of state in `ffd9`

The one count that changes at the V.90 boundary is `ffd9`.  The bits that the
code tests through it show the function of the extra references.  This table
uses the instruction after each `lar ar1, #ffd9`:

| bit tested | IM020104 | IE020202 | IE020706 | Ie030002 |
|---:|--:|--:|--:|--:|
| 0, 1, 2, 3, 15 | yes | yes | yes | yes |
| **4** | 0 | 0 | **2** | 2 |
| **5** | 0 | 0 | **1** | 1 |
| **6** | 0 | 0 | **1** | 1 |
| **7** | 0 | 0 | **1** | 1 |

No x2-only build tests bits 4 through 7 of `ffd9`, and all V.90 builds test
them.  Thus, V.90 comes into this DSP as a nibble of new state in the control
cell that already had the x2 role bits.  Bit 15 of this cell controls the
octet reversal in the transmit chain above.  V.90 also adds the one new host
command, tag `72`.  That is the same shape as the AT surface: one more bit in
the register that already had x2.

### The one real change to the sample write is older than V.90

Between `IE020104` (March 1997) and `IE020202` (December 1997), the direct
write of the codeword to the peripheral window is removed.
`ldp #1fe / sacl @01` and `ldp #1fe / sacl @0c` both go from 2 to 0.  The
total of `ldp #1fe` decreases from 22 occurrences to 2.  The code still uses
the `ff00` page, because it still accesses `ffd9` and `ffdb` through `ar1`.
Thus, this is a change of addressing style in a nine-month rework, not a
change of function.  It occurs in the x2 era, not at the V.90 boundary.
## The four V.90 bits in `ffd9`

We read this from `Ie030002` with its own overlay map (`V90_IMAGES` in
[imodem_x2_map.py](../tools/imodem_x2_map.py)).  The segment table of the
document already gives this map: images 5, 6, 7, 8, 9, 10, 11 at `8000`,
`a000`, `b800`, `9260`, `b000`, `d100`, `9260`.  If we load the trio
`5/11/10` as the first-x2 build joins them, we find only five of the
thirty-five `ffd9` references.  This is because **all four new bits are in
image 6**, the `a000` image, with one more reader in image 11.

| bit | read at | what the branch does |
|---:|---|---|
| 4 | `a978`, `aa12` | steers message assembly.  At `aa12`, clear takes the path that copies `0340`, `0341` and a three-word block from `d9f1` into the buffer at `ddb5`, sets `@7d = ddc3` and calls `aa5f`; set jumps away to `a7c9` |
| 5 | `aa40` | a one-shot.  The reader immediately clears it (`apl *, #ffdf`), then latches `([0340] >> 2) & 1fh` - a five-bit field - into `d9e8`/`d9e9` |
| 6 | `a5ad` | selects the routine pointer written to `@4d`: `c95a` or `c96e`, decided together with a byte at `dcf5` |
| 7 | `cb62` | gates one extra `call a666` inside the per-frame routine that also calls `cbf8` |

Two of the bits have producers that we can identify, and they are the useful
half:

* **Bit 5 is set at `a57a` when `039f` bit 7 is set.**  This document already
  identifies this state, from the Quad, as "select the digital-server receive
  rules".  Thus, bit 5 is the digital-server role that comes into this image.
  Its reader clears the bit and captures a five-bit field.  This is a latch
  of a negotiated field, one time for each entry.
* **Bit 6 is cleared at `a0b3`** when a counter at `@68` gets to 4,
  immediately after a convergence test against `f6c7`.  Thus, it identifies
  the end of a phase, not a configuration.

The code clears all four bits together at `9a24`, `apl *, #000e`, which keeps
only bits 1--3.  This is a mode reset.

### The producers, and what they make the four bits mean

The first search for writers did not find two of them.  It decoded only the
instruction immediately after each `lar ar1, #ffd9`.  We then also permitted
a delay slot or a conditional-execute between the pointer load and the
operation.  This completes the set, and it changes the interpretation:

```text
a7c3  lar ar1, #ffd9
a7c5  bd a824                  ; branch, with the next word in the delay slot
a7c7  opl *, #0010             ; ... which sets bit 4
a7c9  apl *, #ffef             ; a separate entry that clears bit 4

a65c  bit 7, @1f               ; DP is 7 here, so @1f is 039f
a65d  lar ar1, #ffd9
a65f  xc 2, tc
a660  opl *, #0080             ; bit 7 = 039f bit 7
a662  retc tc
a664  opl *, #0008             ; otherwise bit 3 instead
```

| bit | set by | cleared by |
|---:|---|---|
| 4 | `a7c7`, in a delay slot, on the path that branches to `a824` | `a7c9` - which is exactly where its own reader at `aa15` jumps when it finds the bit set |
| 5 | `a57a`, when `039f` bit 7 is set | its reader at `aa40`, first thing |
| 6 | an `opl #0040` present in `IE020706` and `IE020405` | `a0b3`, when the counter at `@68` reaches 4 |
| 7 | `a660`, from `039f` bit 7 - with `a664` setting **bit 3** in the other case | - |

There are three results.

**Bits 5 and 7 are both the digital-server role.**  The code copies `039f`
bit 7 to two locations that need it.  **Bit 3 is the analogue-side twin of
bit 7.**  One of the two is always set.  For this reason, bit 3 was already
in the x2-only builds and bit 7 was not.  The new nibble of V.90 is not four
independent flags.  It is the server role and two handshakes.

**Bit 4 is a one-shot, and we can see the handshake close.**  The code sets
it in a delay slot on the path to `a824`.  When the reader at `aa12` finds it
set, the reader branches to `a7c9`.  The only function of `a7c9` is to clear
the bit again.  One path sets the bit, and the other path uses and clears it.

**Bit 6 has no producer in 3.00.02.**  `IE020706` and `IE020405` both have
`opl #0040` and two clears.  `Ie030002` has only the clears.  In that build,
these are the whole-word writes to `ffd9`:

* The cold-start zero-fill.
* The `or #8000`/`or #0001` of the tag-`70` handler.
* The `or #4000` of tag `72`.

Thus, nothing in the shipped 3.00.02 program can set bit 6.  Thus, `a5ad`
always takes its clear-side branch, and only the byte at `dcf5` controls the
routine choice there.  The x2-only builds never had the bit.  Thus, the bit
came and became dead in the V.90 era.

### Tag `72` lands next door, not here

It is important to keep these items separate, because the two come together.
In this build, the handler of the V.90 command is `9283`:

```text
9283  lamm @7a / sacb            ; the payload
9285  bsar 1 / and #4000
928a  or / sacl [ffd9]           ; payload bit 15 -> ffd9 bit 14
928c  bit 11, [039f]
9290  lacb / and #0bff
9292  xc 2, tc / or #0400        ; force bit 10 when 039f bit 11 is set
9295  sacl [ffdf]                ; the rest -> ffdf
```

Thus, the supervisor calculates the level word
`((n-1)*2|1) << 4 | 0a06h`, and the handler stores all of it in **`ffdf`**,
with the index in bits 4--8.  Only its top bit goes to `ffd9`, as bit
**14**.  The four new bits are next to that bit, not part of it.

## Live 64000 symmetric scrambler confirmation 2026-10-04

The successful `Ie030002.nac` digital pair **does enable GPC scrambling in
both directions**.  It also enables octet bit reversal.  This removes the
activation uncertainty in the earlier IM020104 component reconstruction.
The live data path is eight source bits → GPC → octet reversal → one PCMU
bearer octet at 8000 words/s.  The source includes modem link framing.  It
is not a direct copy of terminal bytes into the B channel.

| Item | Caller | Answerer |
|---|---|---|
| CONNECT | 64000/ARQ/x2/LAPM | 64000/ARQ/x2/LAPM |
| Engine mode `[03e0]` | `0310` | `0210` |
| Scramble flag | `0200` set | `0200` set |
| Width and mask | 8 and `00ff` | 8 and `00ff` |
| `ffd9` reversal bit | `8000` set | `8000` set |
| TX and RX callbacks | `e97e`, `e992` | `e97e`, `e992` |
| TX and RX GPC entries | `9057`, `908e` | `9057`, `908e` |
| Zero-history captures | 2 | 2 |
| TX input snapshots after CONNECT | 6720 | 5504 |
| Consecutive GPC history checks | 6615 | 5418 |

The actual firmware at `e984/e985` tests mode bit 9 and calls `9057` if the
bit is set.  Its receiver at `e99f/e9a0` tests the same flag and calls
`908e`.  The transmit history is `03d8:03d9`, and the receive history is
`031e:031f`.

The initializer `e8e1` clears TX history at `e8e5/e8e6` and RX history at
`e906/e907`.  Read-only snapshots at `e908` find the two histories at zero two
times for each endpoint.  The first time is the initial setup.  The second
time is after the selection of the data callbacks, before CONNECT.  The last
reset captures have `039a=e97e` and `039b=e992`.  The resident callback cells
still contain the previous callbacks until the next dispatch copies them.
The last reset DSP instruction counts are 489442359 on the caller and
645117132 on the answerer.  These are local DSP counters.  Do not compare them
as a common clock.

After CONNECT, snapshots at `e984` record the masked source word and the
history before scrambling.  For each consecutive pair in each captured
window, the next history of the original DSP agrees exactly with the
LSB-first recurrence:

```text
s[n] = u[n] XOR s[n-18] XOR s[n-23]
history = (history >> 1) | (s[n] << 22)
```

All 12033 transitions agree.  The two different markers get to the opposite
DTE.  The DSP errors and the supervisor errors are null, and the two PCM
underrun counts are zero.  The sampled windows are not a complete bearer
recording.  These calls do not prove seven-bit activation, all lower-rate
negotiations, or reset behavior during retrain/fallback.  The two roles use
GPC in this symmetric branch.  The role-selected GPA alternative in the Quad
PCM mapper does not apply only because one endpoint answers.

Evidence: [verification](../artifacts/x2-scrambler-call-reset-20261004/verification.json),
[original instruction listing](../artifacts/x2-scrambler-call-reset-20261004/focused.asm),
and [reproduction notes](../artifacts/x2-scrambler-call-reset-20261004/README.md).


## QF060003 57333 profile correction 4 October 2026

Rate index 15 now builds valid, unique banks with DSP product scaling mode
SPM 1.  The earlier SPM 0 duplicate/non-return results were harness errors.
The default mode-zero profile uses radices 82,70,70,70,70,70 and B=37.
With MD=6, it carries 43 scrambled bits for each six samples (57333⅓ bit/s).
All six signs are differential, and there are no free shaping signs.
Mode/record variants include six banks of 72 entries.  The corrected payload
harness checks all fifteen indices and continuous index-15 source-byte
recovery.  The dedicated profile scan checks 28 valid seeded contexts and
1792 exact-symbol inverses.  See
`../artifacts/x2-57333-profile-20261004/README.md`.  These are component
profiles.  We have not yet proved a negotiated 57333 call or a symmetric 57333
call.


## PCM record to data handoff execution 4 October 2026

The original four-word PCM record receiver of the Quad server now operates
through CRC acceptance and record transfer into its working parameters.  Then
its original scheduler selects a local rate from the peer ceiling and the
local mask.  It makes the banks and starts mapped output.  This is successful
in forty contexts, which include all fifteen indices and sparse reductions of
the local mask.  A 57333 case also completes the 4080-sample countdown into
payload-source activation, and queues the original 0003 notification.  See
[x2-rate-and-data-handoff.md](x2-rate-and-data-handoff.md) for reproduction,
framing, scope and the remaining client measurement-to-record boundary.
This evidence of the shared PCM branch does not prove a complete x2 call or a
lower-rate symmetric call.  It also does not identify the short proprietary
announcement receiver.
