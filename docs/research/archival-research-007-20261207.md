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

**Where the parked selector is read.** A scan of the whole payload for the
declared direct `disp16` forms addressing `DS:0305` finds exactly ten sites
(`F34`). Four compare the parked selector with `9`, two with the sentinel `FF`,
two write it (`06` at `0x2CFA`, `FF` at `0x2E9A`), one pushes it and one stores
the caller's selector:

| File offset | Instruction | Reading |
| --- | --- | --- |
| `0x2CFA` | `MOV byte [0305],06` | an internal re-entry that asks for `LOAD_RES` |
| `0x2D65` | `MOV [0305],AL` | the caller's selector, parked |
| `0x2DE0` | `PUSH word [0305]` | saved into the loader's frame |
| `0x2DF4`, `0x2E5E`, `0x2E71`, `0x2E93` | `CMP byte [0305],09` | the `TEMP_RES` special case |
| `0x2E9A` | `MOV byte [0305],FF` | sentinel |
| `0x2FE9`, `0x300A` | `CMP byte [0305],FF` | sentinel test |

No site in that set compares the parked selector with `6`, with `0C`, or with
any bound that would separate them. The only selector the loader treats specially
is `0209`, and it does so four times: an already-loaded module under `TEMP_RES`
is counted and returned without further work.

**The saved selector, followed one step further.** A scan of storage locations is
not a data-flow trace, and the loader does not keep reading `DS:0305`: it pushes
that word at `0x2DE0` and pops it into its own frame at `0x2DE4`, so a later
selector-dependent step could read `[BP-6]` and never touch `DS:0305` again. The
contiguous decoded loader body (file `0x2D26`–`0x3015`) contains exactly two
accesses to that frame slot: the save at `0x2DE4` and a single read at `0x2F02`,
which feeds `SUB AH,6` directly. Nothing in the decoded body compares it. What that supports is a bounded statement about the forms read — **no observed access
form distinguishes `0206` from `020C`** — and not the stronger claim that no
executive path distinguishes them. A selector re-saved elsewhere, recomputed, or
read through a form outside these windows would not appear, and no complete trace
was performed.

**What the module is told.** After a successful bind the loader computes a
selector delta and passes it to the resource module itself (`F33`):

```text
file 0x2EFE   MOV AX,[BX]              ; module entry word
file 0x2F00   ADD AL,AH
file 0x2F02   MOV AH,[BP-6]            ; the parked selector saved at entry
file 0x2F05   SUB AH,6                 ; 06 → 0, 09 → 3, 0C → 6
file 0x2F08   MOV BP,SP
file 0x2F0A   MOV word [000C],00CD     ; far-call slot, offset 0x00CD
file 0x2F10   CALLF [000C]
```

so the resource receives `AH = selector − 6`. That is the mechanism by which the
two selectors could differ at all: the distinction is *forwarded to the loaded
module*, and no executive-level distinction was observed in the forms read
(`F33`, `F34`). Whether `DMDB.R89` acts on it is a separate question and is not
claimed here.

**Why the Calendar path chooses one or the other.** The Calendar review already
recorded the direction: a preceding helper's signed-positive result selects
`020C`, otherwise `0206`. Nothing found in this campaign changes that. What this
campaign adds is narrower than an answer: both selectors reach the same handler,
both park the same word, and both reach the module with a different `AH`, and no
observed access form distinguishes them inside `DESK`. That is a statement about
the forms that were read, not about every path the executive could take, so
executive-wide equivalence stays provisional. A reader may treat the Calendar
branch as selecting a *module-level* mode, and should not expect a different
executive load path on the located evidence.

**Answers to the six requested sub-questions.**

| Question | Position | Support |
| --- | --- | --- |
| Argument differences | No difference observed in the located path: same name in `DX`, same `ES`, same handler. The only difference located is the `AH` delta finally passed to the module; that is not a statement that no executive path differs elsewhere. | `F32`, `F33` |
| Return values | The shared handler tests the loader result against `1` and otherwise returns; the loader returns `AX = 1` for success and `AX = 0` on the failure paths read. No selector-specific return code appears in the decoded body. | `F33` |
| Lookup and loading behaviour | The same decoded body serves `06`, `09` and `0C`: the name is matched against an autoload-table entry (`DS:0180`, stride `0x0B`, up to `0x20` entries, eight-byte name compare), then a segment is obtained through `INT 21h` `AH=48h`/`0x4B`-family calls seen in the surrounding routine. | `F33` |
| Residency and lifetime | Only `0209` is treated specially: an already-loaded entry is counted and returned, and `06` and `0C` take the same path there. No lifetime difference between `06` and `0C` was observed, which is weaker than saying none exists: the decoded body does not cover every consumer of the saved selector. | `F34` |
| Error behaviour | Shared failure path: the sentinel `FF` is written to `DS:0305`, then retry or the `AX=0` return. No selector-specific error appears in the decoded body. | `F34` |
| Calendar's choice | Signed-positive helper result selects `020C`, otherwise `0206`; the only executive-side consequence located is the `AH` delta, so executive-wide equivalence between the two is not established. | 006 `X13` + `F33` |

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
tested by mask or compared whole. The scan bounds the immediate mask forms it
searched and nothing more: it does **not** establish that no other constant bit
test exists in the module, because a whole-value compare, a jump-table index, an
inline table, or a masking form outside the searched set would all leave a
different trace.

That does not decide which printed page is right. It decides something weaker
and still useful: **the `0x02` mask is not present in the forms
searched**, so a decoder may not justify a `0x02` meaning by pointing at those
immediates in `DMFONT.RES`. `X08` stays `unresolved`, with a measured negative
behind it rather than a hypothesis. A whole-value compare, a jump-table index or
an inline table could still carry the distinction; none was traced to a named
flag, and all of them remain ordinary static work rather than a reason to leave
static analysis behind.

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
format uses for units per em. The word at `+0x10` is the constant `224` in every
face, and `+0x12` is the first value that differs between faces, so the trio
behaves like a constant paired with two face-dependent vertical quantities. These
are **candidate** identities offered to the FF1 campaign, not decoded fields: no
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
`FILER.PDM`'s immediate `18` at `0x1365` and `17` at `0x139A` sit about `0x35`
bytes apart, before the binding routine at `0x6C67` and the far-call thunk at
`0x740D` that the review recorded. These are **candidate selector references**,
not established calls: no consumer of either immediate was traced to the binding
routine or to the thunk, so a wrapper that deletes and then reads the table back
is not established, and the pair says nothing by itself about how Filer stores
or rewrites a row (`F36`).

**The limitation matters more than the count.** Detecting `MOV AX,18` is not
proof that a user's delete operation reaches it. A selector could be loaded from
a table, computed, or reached through a different calling convention, and the
scan sees only one encoding. What the scan establishes is a single bounded
**negative**: neither `CALENDAR.PDM` nor `FILER.PDM` contains the immediate form
of selector `23` anywhere in its payload. It establishes nothing about whether
either application packs. The retained Filer measurements recorded in
[cross-application-db](cross-application-db.md) show two deletions that left
DATA dense and renumbered, so a rewrite demonstrably happens through some route
this scan does not see — which is why the earlier revision's inference that
Filer leaves deleted rows in place is withdrawn outright rather than reworded.
"Calendar does not pack" is likewise unproven: the only support is the absent
immediate, and the same alternative encodings would hide it.

What the negative contributes to `X01` is narrower than a mechanism argument: it
shows that the one encoding looked for is absent, while the Filer measurements
show record positions do change after a deletion. The route that changes them is
unidentified, so the question of what a pack does to surviving record numbers is
still open and 006's `X01` caveat stands unchanged.

**Telecom's immediate stays unclassified, and that is the useful result.**
`TELECOM.PDM` carries the name strings `DMCSR` (file `0x8646`) and `DMGUF`
(`0x862A`) and has no `DMDB` name string at all (`F37`). A name string is not a
binding: this campaign did not locate the routine that consumes either string,
so neither is a demonstrated resource binding. What makes them candidate
references is the form the earlier [database call review](database-call-review.md)
verified in other images — Filer `0x6C67`, Calendar `D7E5` and Address Book
`A1E5` each set `ES` from `DS`, pass a resource name in `DX` and a pointer-slot
offset in `BX`, select `AX=0206` or `020C`, and issue `INT 0E0h` — and the
[Calendar dialog review](calendar-dialog-identity.md) records the same operand
form for `DMCSR` names at Filer `0x69A5` and Address Book `0x9582`. Those
sequences belong to other images and do not establish Telecom's call path. Its
`MOV AX,18` at `0x6289` cannot be called a
Database call site on this evidence, and it cannot be called unrelated to
Database services either: the string's absence bounds one binding mechanism, not
all of them. A resource reached through a pre-bound slot needs no name-bearing
sequence in the image. The immediate's consumer and eventual call target were not
traced, so the site is recorded as an unresolved candidate. That is the
distinction the assignment asked to preserve: a byte pattern is not a call site,
a call site is not proof that an operation is invoked, and an untraced call site
is not proof that the service is absent.

**Communications service surface.** Telecom's payload names the Communications
Manager resource `DMCSR` and `DMGUF`, which makes `DMCSR.R89` a candidate module
for 006's twelve documented `com_*` entries rather than a demonstrated one: the
binding routine for those strings was not traced in this image (`X11`). The
module is a communications component, not a database one, and no receive call
appears in the published prototype list. Where the protocol lives stays open,
with two candidates: code in the application, or an undocumented resource entry
that the published surface omits. A prototype list that lacks a receive call is
evidence about the documented surface, not about every entry a resource exports,
so it does not decide between them. No XMODEM constant table was asserted or
checked in this campaign, so nothing here places the protocol in either
location; the scan that would speak to it is listed in the
[crosswalk](archival-implementation-crosswalk-007.json).

**Serial-port count.** A scan of `DMCSR.R89` in both 3.03 and 3.05 for a `B8` or
`BA` immediate load of the four standard base addresses (`0x3F8`, `0x2F8`,
`0x3E8`, `0x2E8`) finds **none** (`F39`). That is all it finds. An embedded table,
an address moved into another register before use, a computed base, or a value
taken from configuration would each survive the scan, so the result does not show
that no base address is compiled in, and it does not show that port identity
comes from data rather than from code. Port positions and simultaneously active
lines are also separate
quantities: a two-line cap says nothing about how many positions can be
addressed, and the twelve documented communications selectors say nothing about
either.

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

The prefixes identify the rows in the table; the full identities are published
rather than promised. The `DESK.EXE` SHA-256 for each source is
`27df5c7e26312e88f7a7075613a93a871ac71f72ad0a9ccf4ca69e0b508e9a2e` for 3.00,
`ceafb18e3949f4b3f44a2ab2565e9450ff3ff025a3cfd8055eaf908834dfa61b` for both 3.02
sources, `702a5f6237695793a773a327b2b9bedc706cce3d16a52360aa90c4f13f67066a` for
3.03, `1c822291c83ffffafff61e264c0efa63cb57043d9bf46552db3a0fd1a14fcd38` for
03.04.04 OEM and
`0f2a40243c997276904d2555a117c60eedf0016dde073285e8d63c8345a2eba3` for both
03.05.00 sources. The same values are recorded in the
[installation media record](../ecosystem/deskmate-installation-media.json), so a
reader can verify a release identity without private evidence.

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
result above is bounded: two immediate encodings are absent from both builds, so
neither a compiled-in base nor a configuration-driven one is established, and the
declaration difference is not settled by this scan. Application limits,
runtime-service limits, hardware configuration and edition-specific behaviour
stay separate questions; the number of documented communications selectors is not
evidence for any of them.

## 6. Disposition of every targeted contradiction and relation

| Item | Was | Now | Basis |
| --- | --- | --- | --- |
| `L06` `LOAD_RES` vs `NLOAD_RES` | open lead | **open, narrowed** | `06`, `09`, `0C` share one handler and one forwarded delta; no observed access form distinguishes `0206` from `020C`, and equivalence stays provisional (`F32`–`F34`) |
| `X13` Calendar binding | `resolves` | **`refines`** | selector identity unchanged; shared handler and forwarded `AH` located; executive-level equivalence provisional (`F32`, `F33`) |
| nine-byte signature | open question in 006 | **resolved narrowly** | `DESKMATE$` at entry `+3`; equality retains the incumbent vector; family membership, not image identity (`F35`) |
| `X01` record numbers | `refines` | **`refines`, negative only** | no immediate `PACK_TABLE` in Calendar or Filer; the located immediates are candidate selector references; compaction neither shown nor excluded, renumbering still unexplained (`F36`) |
| `X05` Filer soft delete | `supports` | **`refines`, inference withdrawn** | immediate `18` at `0x1365` and `17` at `0x139A` as candidate references, no immediate `23`; no consumer traced, so no delete-and-refetch wrapper; measured Filer deletes renumber DATA, so a rewrite route exists (`F36`) |
| `X08` face-type flags | `unresolved` | **`unresolved`, bounded negative** | the searched `0x02` mask forms are absent from `DMFONT.RES`; other static forms remain (`F40`) |
| `X09` advance-width source | `unresolved` | **`unresolved`, one candidate scoped** | no auxiliary metrics resource in this installation; `DMFONT.RES` names `COBB.FF1`; catalogue records stay open (`F41`) |
| `X11` transfer protocol | `supports` | **`supports`, candidate resource only** | Telecom names `DMCSR` and `DMGUF`; binding not traced, protocol location unresolved, application code and an undocumented resource entry both open (`F37`) |
| `X14` `R89` release | `unresolved` | **`resolves` as a corpus statement; date still open** | first observed 3.03, absent 3.00/3.02, 3.01 unretained (`F38`) |
| `X16` serial ports | `unresolved` | **`unresolved`, two encodings bounded** | no `B8`/`BA` base-port immediate in `DMCSR.R89`; tables, other registers and configuration remain open (`F39`) |
| `F20` flag contradiction | `contradiction` | **unchanged** | recorded, not resolved; only one page can be right and this build does not say which |
| `F24` port declaration | `contradiction` | **unchanged** | a declaration difference, not runtime behaviour |

## 7. Questions that genuinely need native verification

Ordered by how much each would settle. None was attempted; none is authorised by
this assignment.

1. **Which page of `F20` is correct.** Static work still comes first: trace the
   consumers of the face-type byte, including whole-value compares, jump tables
   and inline tables, none of which the mask scan covers. If no consumer is
   found, pass a face-type byte of `0x01` and of `0x02` to `font_face_support`
   in a disposable session and observe whether the face is treated as resident or
   rasterized.
2. **Whether `DMDB.R89` acts on the `AH = selector − 6` delta.** Break at the
   module entry reached through `DS:000C` offset `0x00CD` under `0206` and `020C`
   for the same resource and compare the first divergence. This is the last
   question in the `L06` chain and needs a validated debugger, not display
   stepping. One comparison at one entry shows what that module does with the
   delta for that call; it does not establish equivalence for every caller, and
   a null result there does not show that no executive path acts on it.
3. **Whether a third and fourth port position can be addressed.** With at most
   two lines active, open on `COM3` or `COM4` and read the `com_get_line_states`
   mask. The documented two-active-line cap is common to both declarations, so an
   experiment that opens three lines at once cannot distinguish a two-port
   implementation from a four-port one limited to two active lines; only the
   position test speaks to `X16`. A failure on one edition and one hardware
   configuration bounds the count there and does not settle the declaration
   difference or another edition.
4. **What a `PACK_TABLE` does to surviving record numbers.** Requires a resource
   client and a before/after comparison; no static reading substitutes for it.
   One table and one application give one measured case, not a general rule for
   either application.
5. **Whether either application packs through a non-immediate encoding.** A
   dynamic trace of the DMDB function-id argument during a delete would show
   whether that one operation issues `23` through an encoding the immediate scan
   cannot see. A trace that does not see `23` covers that delete and that
   application only, and would leave other encodings and other operations open.

## 8. Publication and provenance

Nothing here republishes a commercial binary, a disassembly, a complete file
header or vendor font data. The published files carry file names, sizes, SHA-256
digests, offset locators, selector values and short instruction identifiers where
a locator would be ambiguous without them.

The FF1 field table is the one place where measured file content appears, and the
report states what it contains: seven individual values per face — the leading
word at `+0x00`, the byte at `+0x03`, and the words at `+0x08`, `+0x0A`, `+0x10`,
`+0x12` and `+0x14` — for three shipped faces. No complete header, no glyph
directory, no outline or raster bytes and no face file itself is published.
Publishing individual measured values at named offsets is what the earlier font
campaigns already did, and it is what makes the candidate field identities
checkable; the report labels them as candidates rather than decoded fields. If a
later review judges even that too much, those table values are the only block
that would need withholding, and the findings they support are candidate
identities that stand or fall with it.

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
- Ghidra runs: thirteen successful invocations of the existing bounded probe
  over the 03.05 `DESK.EXE` payload, one window each, all recorded in the
  evidence index. A fourteenth attempt passed a comma-separated window list that
  the headless launcher rejected; it produced no output and no log, so it is
  recorded as an attempt rather than as a decode, and its windows were re-run as
  separate invocations.
- `python tools/ghidra/ghidra_toolchain.py --require-ghidra-version 12.2`
  reported a compatible selection before any decode.

No emulator was started. No native execution evidence exists in this campaign,
and every runtime-sounding statement above is a statement about code that was
read, not code that was run.

## 10. Review reconciliation

Two advisory reviews and one static reviewer raised the same class of objection:
claims that outran their scans, plus a handful of arithmetic and provenance
slips. Each was checked against the retained outputs before any text changed.

The arithmetic was wrong in ways that a recount settles. The reference table listed
eleven offsets while the claim said ten and the evidence index counted ten; a
re-run of the published scan specification over the payload returns ten, and the
eleventh row — `0x2C9A`, described as a sentinel write — is not an instruction at
all: the bytes there are `FF 75 06`, a push. The row is removed and the count
stands at ten. In the same block, `ADD AL,AH` and `MOV AH,[BP-6]` had been given
one start address; the retained decode separates them at `0x2F00` and `0x2F02`,
and the intervening `MOV BP,SP` at `0x2F08` had been omitted. The decode arithmetic
was also wrong: the campaign reported five invocations because it counted grouped
window sets. The logs record thirteen successful single-window invocations and one
rejected attempt, and the evidence index now lists all fourteen.

| Review finding | Disposition |
| --- | --- |
| Executive equivalence claimed from a direct-reference scan | Accepted. Narrowed to the observed access forms and the frame slot; `L06` reopened as narrowed and `X13` returned to `refines`. The saved-selector path through `[BP-6]` is now traced within the decoded loader body, which is a real extension of the static work rather than a concession. |
| Serial-address negative generalised to data-driven ports | Accepted. Bounded to the `B8`/`BA` forms; the data-driven inference is withdrawn from `F39`, `X16` and the report. |
| Telecom immediate dismissed as a false positive | Accepted. Reclassified as an unclassified candidate; only the absent name string remains established. |
| Compaction inferred absent from an immediate-only scan | Accepted. `F36` and `X01` now claim only the absent encoding. |
| Filer "never compacts" | Accepted, and further than the reviews asked: [cross-application-db](cross-application-db.md) records two measured Filer deletions that left DATA dense and renumbered, so the inference is withdrawn outright rather than reworded, and `X05` moves to `refines`. |
| Protocol "must" be application code | Accepted. Both candidates are retained and the location is recorded as unresolved. |
| Font mask stated as the module's only bit test | Accepted. Bounded to the searched forms; the claim that native work is the only remaining route is removed and static alternatives are named. |
| 224 assigned to `+0x12` and `+0x14` | Accepted. The constant is assigned to `+0x10` only, and the two face-dependent words are described separately. |
| Release digests promised but shortened | Accepted. Full `DESK.EXE` digests are published for all seven sources and cross-referenced to the ecosystem record. |
| Decode outcomes and totals contradictory | Accepted. Reconciled to thirteen successes plus one failed attempt, with the failed attempt named rather than folded in. |
| 3.01 inventory outcomes overstated | Accepted. Either result now moves or confirms the earliest *observed* occurrence only, and neither dates the introduction. |
| Test sidecar offered a CC alternative | Accepted. The Python test is `GPL-3.0-or-later` only; the JSON and Markdown sidecars keep the documentation expression the policy assigns them. |
| Publication statement denied publishing header contents | Accepted. The statement now describes the seven measured values per face that the table does publish. |
| Catalogue records dropped from `X09` | Accepted. The absence result is scoped to this installation and catalogue records stay open. |
| Port experiment tested three simultaneous lines | Accepted. The experiment now tests the third and fourth positions with at most two lines active. |
| Undocumented resource protocol excluded | Accepted. Retained as an open candidate alongside application code. |
| Worktree contamination disclosure | Verified rather than accepted or denied: the other checkout has no staged change, no commit and no untracked file from this campaign, and the handoff records exactly that. |

Two review points were not adopted as stated. The suggestion that `X13` should
remain `resolves` because the forwarding contract is established was declined: the
entry's own question asks what the executive *does* with the two selectors, and a
scan that cannot see every consumer cannot answer it fully. The suggestion that the
FF1 table should be withdrawn was declined for the reason given in section 8: the
values are individual measurements, not header content, and the findings resting on
them are labelled as candidates.

### Second reconciliation — 2026-12-08

An independent housekeeping re-review of the corrected head accepted the measured
corrections and found four statements that still outran them, plus one class of
overreach in the proposed experiments. Each was checked against the retained
outputs and against the first-round decisions before the text changed.

| Re-review finding | Disposition |
| --- | --- |
| Filer "deletes softly and does not compact" survived in section 4 | Accepted. The sentence is removed, not reworded. The same paragraph now calls the two immediates candidate selector references and states that no consumer was traced, so no delete-and-refetch wrapper is claimed. |
| `F36`, `X01` and `X05` described the located immediates as calls | Accepted. All three now say candidate selector references, and `X05` no longer says the pair shows Filer calling the shared delete and reading the table back. |
| `F33` notes and the sub-question table implied executive-wide equivalence | Accepted. The notes now say no executive-level distinction was observed, and that this is weaker than saying the executive cannot distinguish them. The table says the only executive-side consequence located is the `AH` delta and that equivalence beyond the observed forms is not established. |
| `F37` and `X11` turned name strings into demonstrated binding | Accepted. Both now separate the strings from binding, cite the name-bearing binding form that earlier reviews verified in Filer, Calendar and Address Book, and record that Telecom's own binding edge was not traced. |
| Proposed experiments implied more than a negative outcome shows | Accepted. Each negative outcome is now bounded to the traced operation, session, entry or tested edition, and the `X11` outcome no longer places the protocol in a resource when constants are absent. |

Nothing measured changed in this round. The ten selector sites, the single frame
slot, the thirteen decodes, the seven release digests and the FF1 values stand as
published. Regression tests now reject the withdrawn phrasings by name, and the
test module records that its first two revisions each over-claimed in a specific
and repeatable way.

## 11. Reproduction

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
