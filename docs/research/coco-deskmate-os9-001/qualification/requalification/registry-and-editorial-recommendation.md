# Registry and editorial recommendation (FP-Q008)

**Qualification target:** COCO-RQ010. **No registry file was modified.**

## Registry reconciliation

The existing registry (`docs/ecosystem/deskmate-installation-registry.json`)
has two `other-lineage` rows, `coco-deskmate` and `os9-deskmate`, both citing
only a 1994 community program register. Evidence reviewed:

- The 1994 register names only "the CoCo and Model IV Deskmates" and does not
  describe a distinct "DeskMate for OS-9" product; its feature list covers the
  x86/Model 4 lineage.
- Both Color Computer DeskMate releases (26-3259 and 26-3262) were OS-9
  programs; the 1985 product bundled enough OS-9 to run.

**Recommendation:** treat `os9-deskmate` as an alias/superseded description of
the Color Computer products, not a separate product. Merge it into
`coco-deskmate` (or mark it an explicit alias) and add the verified release
facts (26-3259 1985 64K OS-9 L1; 26-3262 DeskMate 3, available Dec 1986,
printed 1987, 128K OS-9 L2) with the MAME-verified CRC-32 values. Keep milestone
states conservative (no launch observed). Do not imply the 1994 register
substantiates these rows. This is a documentation-governance change for the
operator / FP-Q009, outside this campaign's authority.

## Editorial readiness for FP-Q009

The consolidated research is ready for integration after minor editorial work:

1. Add explicit cross-links from the report to the requalification record and
   mark the historical qualification metadata correction.
2. Keep the distinction between verified facts, observations from media, and
   hypotheses clearly labelled in §7.2 (already largely done).
3. Confirm the `.FIL` prose either lists all three examined files' leading
   three-byte values (the report currently gives two examples of three) or
   says "for example".
4. Retain the outstanding-work list: emulator qualification, two unexamined
   media variants, `.PIC` layout, `.FIL` semantics, registry reconciliation.
5. Ensure the registry reconciliation is performed under a separately reviewed
   change, not inside the research PR.
