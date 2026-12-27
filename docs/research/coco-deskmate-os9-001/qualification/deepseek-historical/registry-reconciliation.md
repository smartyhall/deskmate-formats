# Registry reconciliation — Color Computer / OS-9 DeskMate entries

Scope: the two "other-lineage" rows in
`docs/ecosystem/deskmate-installation-registry.json`:

- `coco-deskmate` ("DeskMate for the Color Computer")
- `os9-deskmate` ("DeskMate for OS-9")

No registry file is modified by this qualification; this note records the
reconciliation finding for the operator or a later documentation change.

## What the registry currently says

Both rows are `lineage: "other-lineage"`, have `media: []`, `observed_version:
null`, and cite only "a 1994 community program register" as their source. Both
have all milestone states at `listed` / `not-established` / `not-observed`.
The only difference is the marketed name and the advertised requirement string
("Color Computer" versus "OS-9 host").

## What the sources show

1. The 1994 register (`dm_progs.txt`, "The Giant List of Deskmate 3 Programs
   v1.00", Kenneth Udut, 20-SEP-1994) names only "the CoCo and Model IV
   Deskmates" in an appeal for information: "I would like information on the
   CoCo and Model IV Deskmates, as I don't know much about them". It does not
   name an "OS-9 DeskMate" product, and its own feature list covers only the
   x86/Model 4 lineage.
2. The producer research and this qualification establish that **both** Color
   Computer DeskMate products (26-3259 and 26-3262) were OS-9 programs; the
   1985 product even bundled enough OS-9 to run without a separate purchase,
   and the 1985 manual has an appendix on loading DeskMate programs from the
   OS-9 command line.
3. No independent source was found for a separate product called "DeskMate for
   OS-9" distinct from the Color Computer products.

## Assessment

The `os9-deskmate` row is best understood as an alias or duplicate description
of the same Color Computer/OS-9 DeskMate products, not as independent evidence
of a third DeskMate release. Keeping both rows as if they were separate
products overstates the evidence.

## Recommended disposition (not applied here)

1. Merge `os9-deskmate` into `coco-deskmate` (or convert it to an explicit
   alias/superseded row) with a note that it is the OS-9 runtime description
   of the Color Computer products.
2. Add the now-substantiated media identity and release facts from the
   producer research: 26-3259 (1985, OS-9 Level One, 64K) and 26-3262
   (DeskMate 3, available Dec 1986, printed 1987, OS-9 Level Two, 128K) with
   the MAME-verified CRC-32 values.
3. Keep milestone states conservative: media can be listed from verified
   images, but no installation, launch or cold launch has been observed.
4. Do not imply that the 1994 register substantiates these rows; it only
   supplies a name-level mention.

Any such edit is a documentation-governance change outside this qualification's
authorization and should be reviewed separately.
