# Archival research 007 — documentary contradictions and runtime implementation crosswalk

This campaign continues the [archival research 006](archival-research-006-20261202.md)
documentary programme by moving from *what the documents say* to *what the
retained implementations actually do*, where a static reading can settle the
question. It adds eleven findings, `F32`–`F42`, recorded in
[the implementation findings](archival-implementation-findings-007.json), and
eight [implementation crosswalk](archival-implementation-crosswalk-007.json)
entries that replace four earlier `unresolved` relations with a measured
position or a bounded negative result.

It used no emulator, no guest, no native execution and no OCR service. Every
observation below is either a decoded instruction sequence in an original
retained image, a raw byte or table in one, or a file identity measured across
retained release trees. Static analysis addresses are synthetic and are labelled
as such; they are never presented as guest addresses.

## 1. What was analysed, and how identity was established

The campaign reused the qualified Ghidra 12.2 installation and the JDK 25 it
requires, selected through the existing
[toolchain driver](../../tools/ghidra/ghidra_toolchain.py) rather than a new
environment. The exact selection is recorded in the
[implementation evidence index](archival-implementation-evidence-007.json):
Ghidra `12.2`, build `2026-Oct-16 1220 UTC`, revision `8ca9077…`, Temurin
`25.0.5.1+2`.

Each image was imported as its **MZ payload** — the original file from its
header size onward — with the explicit `x86:LE:16:Real Mode` processor, a
synthetic base of `1000:0000`, and `-noanalysis`. Decoding used the existing
bounded straight-line probe, which follows no branch graph and modifies no
program byte. The conversion used throughout is

```text
file offset f  →  synthetic linear 0x10000 + (f − header_size)
```

where every retained image in this campaign has a `0x200`-byte MZ header
(`cparh = 0x20`). `file` values quoted below are therefore absolute offsets in
the original executable, which is how the earlier
[Calendar binding](calendar-binding-25.md) review already recorded its windows.
A synthetic address such as `1000:2b65` is a tool coordinate and is not a guest
segment:offset.

The primary subject is the retained generic DeskMate 03.05.00 installation
(`DESK.EXE` SHA-256 `0f2a4024…a2eba3`), the same installation the 006 crosswalk
and the database call review used, so the findings attach to existing project
coordinates rather than to a new specimen.

**Limits, stated once and applying throughout.** A decoded instruction is not a
taken branch. Where this report says "the loader passes X", it means the
instruction that would compute and pass X is present at a located offset on a
path whose entry conditions were read; it does not mean a guest executed it. No
claim here depends on decompiler output, `FUN_*` names or autoanalysis
boundaries, and none was used.

## 2. Phase A — `DM_EXEC_LOAD_RES` versus `DM_EXEC_NLOAD_RES`

006 established the selector identity (`0206` = `DM_EXEC_LOAD_RES`, `020C` =
`DM_EXEC_NLOAD_RES`) and left the distinction between them as lead `L06`. The
dispatch path answers it, and the answer is not the obvious one.

**`ALOAD` dispatch table.** The `ALOAD` class entry at file `0x065F` is a
counting dispatcher: it takes the table pointer in `SI`, the saved `AL` in a
stack word, caps `AL` with the table's first byte, doubles the index, loads a
near offset from the table, stores it in the `DS:0410` cell and jumps through
that cell. The table at file `0x0686` begins with the cap byte `0x0D` and holds
fourteen near offsets (`F32`). Three of them are the same value:

| `AL` | Documented name | Table entry → image offset | File offset |
| --- | --- | --- | --- |
| `06` | `DM_EXEC_LOAD_RES` | `0x0505` | `0x0705` |
| `09` | `DM_EXEC_TEMP_RES` | `0x0505` | `0x0705` |
| `0C` | `DM_EXEC_NLOAD_RES` | `0x0505` | `0x0705` |

The 006 crosswalk recorded only the `06`/`0C` pair sharing an entry. The third
member, `0209` (`DM_EXEC_TEMP_RES`), was not in that record, and it is the one
the implementation distinguishes (`F33`). The neighbouring entries differ:
`07` → `0x0513`, `08` → `0x0518`, `0B` → `0x051D`, `0D` → `0x045A`.

**The shared handler.** At file `0x0705` the handler calls a two-instruction
stub at file `0x2D65` whose first instruction stores `AL` into a module word at
`DS:0305` and whose second copies `DX` — the resource name offset — into `AX`,
then jumps to the shared loader at image `0x2BCE`. The selector is therefore not
consumed by dispatch at all; it is parked in mutable module state and the name is
forwarded.

**Where the parked selector is read.** A scan of the whole payload for direct
`disp16` references to `DS:0305` finds exactly ten sites, and every comparison
among them is against `9` or against the sentinel `FF` (`F34`):

| File offset | Instruction | Reading |
| --- | --- | --- |
| `0x2C9A` | `MOV byte [0305],FF` | sentinel, retry after a failed step |
| `0x2CFA` | `MOV byte [0305],06` | an internal re-entry that asks for `LOAD_RES` |
| `0x2D65` | `MOV [0305],AL` | the caller's selector, parked |
| `0x2DE0` | `PUSH word [0305]` | saved into the loader's frame |
| `0x2DF4`, `0x2E5E`, `0x2E71`, `0x2E93` | `CMP byte [0305],09` | the `TEMP_RES` special case |
| `0x2E9A` | `MOV byte [0305],FF` | sentinel |
| `0x2FE9`, `0x300A` | `CMP byte [0305],FF` | sentinel test |

There is no site that compares the parked selector with `6`, with `0C`, or with
any bound that would separate them. **At the executive level in this build,
`0206` and `020C` are not distinguished.** The only selector the loader treats
specially is `0209`, and it does so four times: an already-loaded module under
`TEMP_RES` is counted and returned without further work.

**What the module is told.** After a successful bind the loader computes a
selector delta and passes it to the resource module itself (`F33`):

```text
file 0x2F00   MOV AX,[BX]              ; module entry word
file 0x2F02   ADD AL,AH
file 0x2F02   MOV AH,[BP-6]            ; the parked selector saved at entry
file 0x2F05   SUB AH,6                 ; 06 → 0, 09 → 3, 0C → 6
file 0x2F0A   MOV word [000C],00CD     ; far-call slot, offset 0x00CD
file 0x2F10   CALLF [000C]
```

so the resource receives `AH = selector − 6`. That is the mechanism by which the
two selectors could differ at all: the distinction is *forwarded to the loaded
module*, not implemented in the executive. Whether `DMDB.R89` acts on it is a
separate question and is not claimed here.

**Why the Calendar path chooses one or the other.** The Calendar review already
recorded the direction: a preceding helper's signed-positive result selects
`020C`, otherwise `0206`. Nothing found in this campaign changes that. What the
implementation adds is that the choice has no effect inside `DESK`: both reach
the same handler, both park the same word, and both reach the module with a
different `AH`. A reader should therefore treat the Calendar branch as selecting
a *module-level* mode, and should not expect a different executive load path.

**Answers to the six requested sub-questions.**

| Question | Position | Support |
| --- | --- | --- |
| Argument differences | None at the executive: same name in `DX`, same `ES`, same handler. The only difference is the `AH` delta finally passed to the module. | `F32`, `F33` |
| Return values | The shared handler tests the loader result against `1` and otherwise returns; the loader returns `AX = 1` for success and `AX = 0` on the failure paths read. No selector-specific return code was found. | `F33` |
| Lookup and loading behaviour | Identical for `06`, `09`, `0C`: the name is matched against an autoload-table entry (`DS:0180`, stride `0x0B`, up to `0x20` entries, eight-byte name compare), then a segment is obtained through `INT 21h` `AH=48h`/`0x4B`-family calls seen in the surrounding routine. | `F33` |
| Residency and lifetime | Only `0209` is treated specially: an already-loaded entry is counted and returned. `06` and `0C` take the same path. A lifetime difference between `06` and `0C` is therefore *not* implemented in `DESK`. | `F34` |
| Error behaviour | Shared failure path: sentinel `FF` written to `DS:0305`, then retry or the `AX=0` return. No selector-specific error was found. | `F34` |
| Calendar's choice | Signed-positive helper result selects `020C`, otherwise `0206`; the executive consequence is the `AH` delta only. | 006 `X13` + `F33` |

**The nine-byte signature.** The 006 report left it open whether the signature the
DESK installation path tests identifies the executive's own handler or an
arbitrary retained vector. The bytes answer it (`F35`). The bootstrap entry at
file `0x429F` is a two-byte jump followed by a `NOP` at `0x42A1`, and then at
`0x42A2` the nine bytes

```text
44 45 53 4b 4d 41 54 45 24      D E S K M A T E $
```

The installation path at file `0x37B0` reads the current `INT E0` vector with
`INT 21h` `AX=35E0h`, saves its `ES:BX` words, and — when the vector is not
null — compares nine bytes at `ES:BX+3` with its own copy. Equality takes the
branch at `0x37DA` that returns with carry set and a status offset; inequality
falls through to `MOV DX,004F` / `MOV AX,25E0h` / `INT 21h`, which installs the
handler at `CS:004F`.

So the signature is a **name-bearing entry header at a fixed distance from the
entry point**: a three-byte preamble and the product name. It positively
identifies *a handler that presents the DESKMATE entry signature*. It does not
authenticate the handler's code, it cannot distinguish one DESKMATE executive
build from another, and a foreign handler that copies eleven bytes would pass.
The correct statement is narrower than "the executive's own handler" and
stronger than "an arbitrary vector": the check establishes family membership by
name, not image identity.

## 3. Phase B — font-type flags and metrics

**The contradiction survives the implementation.** `DMFONT.RES` (03.05,
39,633 bytes) contains exactly ten `TEST AL,1` sites, one `AND AL,1`, and **no
immediate test of `0x02`** in any of the forms scanned (`TEST AL,2`,
`TEST AH,2`, `AND AL,2`) (`F40`). The module is a Microsoft C 1987 build — its
own run-time copyright string is present — so a type byte would normally be
tested by mask or compared whole; on this build the only constant bit test in
the module is bit 0.

That does not decide which printed page is right. It decides something weaker
and still useful: **the `0x02` mask is not part of this module's constant
vocabulary**, so a decoder may not justify a `0x02` meaning by pointing at
`DMFONT.RES`. `X08` stays `unresolved`, with a measured negative behind it
rather than a hypothesis. A whole-value compare or a table lookup could still
carry the distinction, and neither was traced to a named flag.

**Face files are resolved by name at run time.** `DMFONT.RES` contains the
literal `DMFONT.RES` and the literal `COBB.FF1` among its strings (`F41`). That
is a concrete field identity for the `X09` question: the resource holds a face
*filename*, not a numeric face identifier, which is consistent with 006's
reading that the SDK has no numeric face ID and with 005's Express Publisher
observation that the catalogue numbering is application-side.

**Advance-width source: what was and was not established.** Three candidate
sources were named in the assignment — FF1 outline data, an auxiliary metrics
resource, catalogue records, runtime defaults. The retained installation settles
one of them by absence: there is no separate font-metrics resource in the 03.05
tree. `DMFONT.RES` is the only font resource and it names FF1 files directly
(`F41`). That makes an undocumented auxiliary metrics resource the least likely
of the four for this installation, and it leaves FF1-internal data as the
remaining file-side candidate. It does **not** show that advances come from the
FF1 body; a cached width table built at load time would look the same from
outside. `X09` therefore moves from "unresolved, no candidate eliminated" to
"unresolved, auxiliary resource eliminated for 03.05".

**Field identities for the FF1 campaign.** Measured header values for the three
shipped faces (`F42`), all with the same shape:

| Offset | `COBB.FF1` | `DIXON.FF1` | `MARIN.FF1` | Candidate identity |
| --- | --- | --- | --- | --- |
| `+0x00` | `bd 7a` | `bd 7a` | `bd 7a` | leading signature `0x7ABD` |
| `+0x03` | `01` | `01` | `01` | constant across all three |
| `+0x08` | `e8 03` | `e8 03` | `e8 03` | `1000` in every face |
| `+0x0a` | `0a 00` | `0a 00` | `0a 00` | `10` |
| `+0x10` | `e0 00` | `e0 00` | `e0 00` | `224` |
| `+0x12` | `e0 ff` | `d4 ff` | `b8 ff` | `−32`, `−44`, `−72` — the first value that differs |
| `+0x14` | `f9 fc` | `67 fc` | `66 fc` | negative, face-dependent |

`1000` in the same position in all three files is the kind of value a scalable
format uses for units per em, and the `+0x10`/`+0x12`/`+0x14` trio behaves like
vertical metrics because it is the first region that varies per face. These are
**candidate** identities offered to the FF1 campaign, not decoded fields: no
page or module in this campaign names them, and the report does not assign a
meaning to the constant `+0x03` byte.

## 4. Phase C — database and communications selector audit

**What the applications issue.** Bounded scans for the `MOV AX,imm16` form of
three database function selectors (`F36`):

| Image | `DELETE_ROW` 18 (`0x0012`) | `PACK_TABLE` 23 (`0x0017`) | `GET_RECORD` 17 (`0x0011`) |
| --- | --- | --- | --- |
| `CALENDAR.PDM` | `0xA71F`, `0xAF14`, `0xBFAE` | none | `0x1FE6`, `0x20CC`, `0x23D1`, `0x3A45`, `0xA04F`, `0xA0B7` |
| `FILER.PDM` | `0x1365` | none | `0x139A` |
| `TELECOM.PDM` | `0x6289` | none | `0x3731`, `0x5018`, `0x5360` |

Read with the earlier [database call review](database-call-review.md) coordinates,
`FILER.PDM`'s `MOV AX,18` at `0x1365` and `MOV AX,17` at `0x139A` sit about
`0x35` bytes apart in one routine, well before the binding routine at `0x6C67`
and the far-call thunk at `0x740D` that the review recorded. That is the shape of
a delete-then-refetch wrapper, and it is consistent with the 006 `X05` reading:
Filer deletes softly and does not compact (`F36`).

**The limitation matters more than the count.** Detecting `MOV AX,18` is not
proof that a user's delete operation reaches it. A selector could be loaded from
a table, computed, or reached through a different calling convention, and the
scan sees only one encoding. What the scan *does* establish with high confidence
is a **negative**: neither `CALENDAR.PDM` nor `FILER.PDM` contains the immediate
form of selector `23` anywhere in its payload. If either application packs its
tables, it does so through an encoding this scan does not cover. On the evidence
available, "Calendar does not pack and Filer does not compact" is supported for
the immediate form and remains an inference in general.

`PACK_TABLE` absent in both is the load-bearing part for `X01`: it removes the
common mechanism by which stored record numbers could be rewritten behind an
application's back. It does not establish what a pack does to surviving record
numbers, and 006's `X01` caveat stands unchanged.

**Telecom is a false positive, and that is the useful result.** `TELECOM.PDM`
has no `DMDB` name string at all; it binds `DMCSR` (file `0x8646`) and `DMGUF`
(`0x862A`) (`F37`). Its `MOV AX,18` at `0x6289` is therefore *not* a Database
call — it is an immediate that happens to equal the selector value. This is
exactly the distinction the assignment asked to preserve: the existence of a byte
pattern is not a call site, and a call site is not proof that an operation is
invoked.

**Communications service surface.** Telecom binds the Communications Manager
resource by name, which is the first measured confirmation at the application
level that 006's twelve documented `com_*` entries belong to a module Telecom
loads (`X11`). The module is `DMCSR.R89`, not a database component, and no
receive call appears in the published prototype list, so a transfer protocol must
still be application code. No XMODEM constant table was asserted; that check was
not run and is listed as an open question below.

**Serial-port count.** A scan of `DMCSR.R89` in both 3.03 and 3.05 for the
immediate form of the four standard base addresses (`0x3F8`, `0x2F8`, `0x3E8`,
`0x2E8`) finds **none** (`F39`). Port identity is therefore data-driven in this
module — consistent with the documented `COM_STATE`/`CPARMS` structures and with
`com_set_parms`, and consistent with either documented port declaration. The
number of documented communications selectors is likewise unrelated to the
number of usable serial ports: twelve selectors, and no base address compiled in.

## 5. Phase D — release boundaries

**`R89` first appears in 3.03 among retained releases** (`F38`). The inventory is
file-level and hash-verified across every retained installed tree and the
distribution media that were already extracted:

| Release | Source | `DESK.EXE` (first 12) | `.R89` files |
| --- | --- | --- | --- |
| 3.00 | installed tree | `27df5c7e2631` | 0 |
| 3.02 | installed tree | `ceafb18e3949` | 0 |
| 3.02 | distribution media (`dm302dk1`) | `ceafb18e3949` | 0 |
| 3.03 | installed tree | `702a5f623769` | 3 — `DMCSR`, `DMDB`, `DMGUF` |
| 03.04.04 OEM | installed tree | `1c822291c83f` | 3 |
| 03.05.00 | installed tree | `0f2a40243c99` | 3 |
| 03.05.00 | nine-ZIP distribution media | `0f2a40243c99` | 3 |

Four distinct states must be kept apart, and only three are established:

- **First observed presence: 3.03.** Established — three `.R89` files in a
  hash-identified 3.03 installation.
- **Demonstrated absence: 3.00 and 3.02.** Established for the retained
  installations and for the 3.02 distribution media. Not established for every
  3.02 build.
- **Earliest retained occurrence: 3.03.** The same observation, stated as a
  property of the corpus rather than of the product.
- **Proven introduction: not established.** 3.01 is referenced by a contemporary
  program list in the ecosystem catalogue and was never acquired, so a `R89`
  shipped in an unretained 3.01 build would not appear in this inventory.

That is enough to dispose of 006's `X14` wording: the sentence attributing `R89`
to "3.3" is consistent with the first retained occurrence, and the sentence
attributing it to "3.05" is contradicted as a *first-introduction* claim by the
3.03 installation. The introduction date itself remains open, and this report
does not claim one.

**Module identity across releases.** The same inventory separates module-level
change from file-level presence (`F38`). `DMDB.R89` is byte-identical in 03.04.04
OEM and 03.05 (`799444bb…`, 1,109 bytes) but different in 3.03 (`5051e8d2…`,
1,117 bytes), so the database component changed once between 3.03 and 3.04 and
then held. `DMCSR.R89` has three distinct builds (79,983 / 81,219 / 80,911
bytes). `TELECOM.PDM` is byte-identical in 3.00 and 3.02 (`bb42c3ec…`) and then
diverges in every later release — so the communications application
changed between 3.02 and 3.03, the same boundary as the `R89` extension itself.

**Serial-port capability across editions.** Nothing measured here supports a
port count. The documentary difference 006 recorded — two declared ports in the
3.03 header, four on the 03.05 replacement page, both with a two-active-line cap
— remains a difference between sources (`X16`, still `unresolved`). The negative
result above is the contribution: the runtime module does not compile a port
table in, so the declaration difference cannot be resolved by reading
`DMCSR.R89` for base addresses. Application limits, runtime-service limits,
hardware configuration and edition-specific behaviour stay separate questions;
the number of documented communications selectors is not evidence for any of
them.

## 6. Disposition of every targeted contradiction and relation

| Item | Was | Now | Basis |
| --- | --- | --- | --- |
| `L06` `LOAD_RES` vs `NLOAD_RES` | open lead | **dispositioned** | `06`, `09`, `0C` share one handler; the executive distinguishes only `09`; the selector reaches the module as `AH = selector − 6` (`F32`–`F34`) |
| `X13` Calendar binding | `resolves` | **`resolves`, strengthened** | selector identity unchanged; executive consequence now located (`F32`, `F33`) |
| nine-byte signature | open question in 006 | **resolved narrowly** | `DESKMATE$` at entry `+3`; equality retains the incumbent vector; family membership, not image identity (`F35`) |
| `X01` record numbers | `refines` | **`refines`, one inference narrowed** | no `PACK_TABLE` immediate in Calendar or Filer; renumbering inside a pack still unknown (`F36`) |
| `X05` Filer soft delete | `supports` | **`supports`, call site located** | `MOV AX,18` at `0x1365`, `MOV AX,17` at `0x139A`, no `23` (`F36`) |
| `X08` face-type flags | `unresolved` | **`unresolved`, negative measured** | no immediate `0x02` mask in `DMFONT.RES`; the contradiction cannot be settled from this module (`F40`) |
| `X09` advance-width source | `unresolved` | **`unresolved`, one candidate eliminated** | no auxiliary metrics resource; `DMFONT.RES` names `COBB.FF1` (`F41`) |
| `X11` transfer protocol | `supports` | **`supports`, resource identified** | Telecom binds `DMCSR` and `DMGUF`, has no `DMDB` (`F37`) |
| `X14` `R89` release | `unresolved` | **`resolves` as a corpus statement; date still open** | first observed 3.03, absent 3.00/3.02, 3.01 unretained (`F38`) |
| `X16` serial ports | `unresolved` | **`unresolved`, with a negative** | no base-port immediates in `DMCSR.R89`; declarations still differ (`F39`) |
| `F20` flag contradiction | `contradiction` | **unchanged** | recorded, not resolved; only one page can be right and this build does not say which |
| `F24` port declaration | `contradiction` | **unchanged** | a declaration difference, not runtime behaviour |

## 7. Questions that genuinely need native verification

Ordered by how much each would settle. None was attempted; none is authorised by
this assignment.

1. **Which page of `F20` is correct.** Pass a face-type byte of `0x01` and of
   `0x02` to `font_face_support` in a disposable session and observe whether the
   face is treated as resident or rasterized. This is the only remaining way to
   settle it: the implementation offers no mask.
2. **Whether `DMDB.R89` acts on the `AH = selector − 6` delta.** Break at the
   module entry reached through `DS:000C` offset `0x00CD` under `0206` and `020C`
   for the same resource and compare the first divergence. This is the last
   question in the `L06` chain and needs a validated debugger, not display
   stepping.
3. **Whether `com_get_line_states` can report a third open line.** Open three
   ports on a machine that has them and read the mask; this decides `X16`'s
   runtime half.
4. **What a `PACK_TABLE` does to surviving record numbers.** Requires a resource
   client and a before/after comparison; no static reading substitutes for it.
5. **Whether either application packs through a non-immediate encoding.** A
   dynamic trace of the DMDB function-id argument during a delete would close the
   remaining gap in `X01` that the immediate scan leaves.

## 8. Publication and provenance

Nothing here republishes a commercial binary, a disassembly, header contents or
vendor font data. The published files carry file names, sizes, SHA-256 digests,
offset locators, selector values and short instruction identifiers where a
locator would be ambiguous without them. The retained installations, the Ghidra
projects and the decoded listings stay outside Git.

Evidence classes for this campaign are implementation-side and are enforced by
test:

- `static-instruction` — an instruction sequence decoded from original bytes at
  a stated file offset;
- `static-data` — a raw table, byte string or immediate scan in an original
  image;
- `measured-file` — a size, digest or presence observation across retained
  release trees;
- `documentary` — a statement carried from the 006 corpus, labelled as such and
  not re-verified here.

Keeping these apart is the point of the campaign: a decoded table is not a taken
branch, a byte pattern is not a call site, and a file inventory is not a release
note.

## 9. Verification

- `python tools/audit_repository.py`, `python -m reuse lint` and `ruff check`
  over the changed tree.
- `python -m unittest tests.portable.test_archival_implementation_007` —
  identifier uniqueness, crosswalk coverage, evidence-class and digest rules,
  release-inventory arithmetic, and the negative results checked directly.
- `python -m unittest tests.portable.test_archival_crosswalk` — the campaign 006
  publication is unmodified and still passes.
- Ghidra runs: five invocations of the existing bounded probe over the 03.05
  `DESK.EXE` payload, each recorded in the evidence index with its windows. One
  invocation failed to accept a comma-separated window list on the headless
  command line and produced no output; the windows were re-run one per
  invocation and the failed invocation is recorded rather than discarded.
- `python tools/ghidra/ghidra_toolchain.py --require-ghidra-version 12.2`
  reported a compatible selection before any decode.

No emulator was started. No native execution evidence exists in this campaign,
and every runtime-sounding statement above is a statement about code that was
read, not code that was run.

## 10. Reproduction

The toolchain and the payload extraction are the two steps that must be right;
both are recorded in the evidence index.

```console
python tools/ghidra/ghidra_toolchain.py --require-ghidra-version 12.2
# extract each image's payload from its MZ header (cparh * 16) into a private directory
analyzeHeadless <PROJECT_DIR> <PROJECT> -import <TAG>.pay \
    -processor "x86:LE:16:Real Mode" -loader BinaryLoader \
    -loader-baseAddr 0x10000 -noanalysis \
    -scriptPath tools/ghidra -postScript BoundedDecode.java \
    --windows 0x65f:0x690 --file-base 0x200 --address-base 0x10000
```

The private project directory, the payload copies and the decoded logs are host
paths and are not committed. [The evidence index](archival-implementation-evidence-007.json)
lists every window that was decoded, so a reader can re-run exactly the windows
this report relies on.
