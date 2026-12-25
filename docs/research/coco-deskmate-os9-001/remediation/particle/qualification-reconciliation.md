# Qualification metadata reconciliation — producer addendum

**Campaign:** FP-Q007 / COCO-REMED-001-PARTICLE
**Prepared by:** Particle-1, the original producer of COCO-RECON-001
**Prepared:** 2026-12-25
**Status:** producer reconciliation, **not** an independent reviewer endorsement

This document corrects procedural and metadata statements in the two
independent qualification submissions that were found to be inaccurate during
subsequent inspection. It is an addendum. It does not edit, replace or endorse
either review, and the original reviewer wording, identifiers and verdicts are
preserved unchanged as historical evidence in
`qualification/deepseek/` and `qualification/deepseek-historical/`.

Everything below is a *producer* statement about how the record should be read.

## 1. What the record actually shows

| Question | Recorded fact |
| --- | --- |
| Original producer of COCO-RECON-001 | Particle-1 |
| Technical qualification reviewer model | DeepSeek V4.1 Flash |
| Historical qualification reviewer model | DeepSeek V4.1 Flash |
| Are producer and historical reviewer the same model family? | No. The historical review's claim to that effect is unsupported. |
| What is the actual model-diversity limitation? | Both completed qualification campaigns used the **same reviewer model**. |
| Was a second historical qualification completed? | No. The GLM historical qualification was interrupted by repeated service-routing failures. It was not completed and not published. |

### 1.1 The unsupported claim

`qualification/deepseek-historical/qualification-report.md` §1 states:

> "Model-diversity limitation: this reviewer is from the same model family as
> the producer, so the qualification cannot be treated as cross-family
> validation."

That sentence is preserved as it was written, but it is not correct as a
description of the record. The producer of COCO-RECON-001 was Particle-1, not a
DeepSeek-family model, so the reviewer and the producer were not of one family
and the two campaigns *are* cross-family relative to each other.

### 1.2 The limitation that does apply

The real limitation is narrower and, in one respect, more serious:

- The technical qualification (`COCO-QUAL-001-DEEPSEEK`, PR #339) and the
  historical qualification (`COCO-QUAL-003-DEEPSEEK`, PR #340) were both
  performed by **the same reviewer model, DeepSeek V4.1 Flash**. They are two
  campaigns, but not two independent reviewer perspectives.
- A shared reviewer model means a shared blind spot. Where the two
  qualifications overlap — the `.PIC` counts, the `.FIL` markers, the media
  hashes, the `coco-deskmate`/`os9-deskmate` registry question — their
  agreement is corroboration by the same model, not cross-model
  corroboration.
- An interrupted GLM historical qualification exists in the private campaign
  record but produced no published deliverable. It cannot be cited as a third
  opinion.

Neither qualification was therefore "cross-family validation" of the
*qualifications themselves*, even though each was independent of the producer.

### 1.3 What would fix it

A subsequent qualification by a model family that has not yet reviewed this
material would resolve the limitation. This campaign does not attempt it and
does not treat its own remediation as that qualification.

## 2. Identifier convention

The historical review used `F01`–`F23`. The requested convention is
`COCO-Q003-F001`–`COCO-Q003-F023`. The mapping is one-to-one and the original
identifiers are retained alongside the normalised ones in
`findings-disposition.json`.

| Original | Normalised | Kinds | Original verdict |
| --- | --- | --- | --- |
| F01 | COCO-Q003-F001 | positive verification | verified |
| F02 | COCO-Q003-F002 | positive verification | verified |
| F03 | COCO-Q003-F003 | positive verification | verified |
| F04 | COCO-Q003-F004 | positive verification | verified |
| F05 | COCO-Q003-F005 | positive verification | verified |
| F06 | COCO-Q003-F006 | positive verification | verified |
| F07 | COCO-Q003-F007 | positive verification | verified |
| F08 | COCO-Q003-F008 | positive verification | verified |
| F09 | COCO-Q003-F009 | positive verification | verified |
| F10 | COCO-Q003-F010 | positive verification whose own claim and evidence disagree | verified |
| F11 | COCO-Q003-F011 | positive verification | verified |
| F12 | COCO-Q003-F012 | positive verification | verified |
| F13 | COCO-Q003-F013 | positive verification | verified |
| F14 | COCO-Q003-F014 | positive verification | verified |
| F15 | COCO-Q003-F015 | previously unverified claim, upgraded | upgraded-verified |
| F16 | COCO-Q003-F016 | partially upgraded claim | partially-upgraded |
| F17 | COCO-Q003-F017 | positive verification | verified |
| F18 | COCO-Q003-F018 | **defect** (quantitative error) | incorrect-count |
| F19 | COCO-Q003-F019 | positive verification | verified |
| F20 | COCO-Q003-F020 | confirmed limitation | verified |
| F21 | COCO-Q003-F021 | **recommendation** | verified |
| F22 | COCO-Q003-F022 | **defect** (wording) | wording-stronger-than-source |
| F23 | COCO-Q003-F023 | not tested | documentary-only-not-tested |

Technical findings keep their issued identifiers
`COCO-Q001-F001`–`COCO-Q001-F008`.

## 3. Positive verification is not a defect

Seventeen of the twenty-three historical records (F01–F09, F11–F14, F17,
F19, F20) are **positive verification records**: the reviewer checked a claim
and found it sound. They are recorded with a disposition of `CONFIRMED`, which
means "the claim still holds after remediation", not "a defect was found and
fixed".

Only two records are actual defects in the producer's material:

| Record | Kind | Severity |
| --- | --- | --- |
| F18 / COCO-Q003-F018 | quantitative error (`.PIC` counts) | minor |
| F22 / COCO-Q003-F022 | wording stronger than the source | minor |

Two further records are not defects but also not clean bills of health:

| Record | Kind | Handling |
| --- | --- | --- |
| F21 / COCO-Q003-F021 | recommendation (registry reconciliation) | deferred; the production registry was not modified |
| F23 / COCO-Q003-F023 | not tested (emulator claims) | documented limitation; still outstanding |

F10 is recorded as `DISPUTED WITH EVIDENCE` because the finding's own claim
(600–9600) contradicts its own evidence (300–9600) and the sources were
re-examined rather than summarised. The investigation is in the remediation
report; it does not overturn the reviewer's substantive point that the feature
list is accurate.

## 4. Severity classification

The historical review did not give the F01–F23 records a uniform severity
scale. This reconciliation supplies one, for consistency with the technical
register:

| Severity | Definition | Records |
| --- | --- | --- |
| minor | an inaccuracy that does not change any load-bearing claim | F18, F22 |
| advisory | a recommendation, not a finding about the current text | F21 |
| limitation | a stated scope limit, not an error | F20, F23 |
| none (verified) | a claim that was checked and holds | F01–F17, F19 |

No historical finding was classified above minor. The technical register
carries the higher severities: two MEDIUM (F001, F003) and three LOW (F002,
F004, F005).

## 5. Verdict vocabulary

The historical review's overall verdict is `qualified-with-minor-corrections`
with a confidence statement of "high for documentary claims; medium for
media-level claims that required re-acquisition".

Normalised onto the requested qualification vocabulary:

| Reviewer wording | Standardised value |
| --- | --- |
| `qualified-with-minor-corrections` | **PASS WITH MINOR CORRECTIONS** |
| confidence: high / medium | HIGH for documentary claims; MEDIUM for media-level claims requiring re-acquisition |
| recommendation: publish the qualification branch, producer report may stand | `ACCEPT WITH DOCUMENTED LIMITATIONS` for the producer submission |

The technical review's verdict is already in the standard vocabulary:
`ACCEPT WITH DOCUMENTED LIMITATIONS`, with MEDIUM 2, LOW 3, INFORMATIONAL 3,
HIGH 0, CRITICAL 0.

For the record, the historical review's own §2.1 corrections table (C1–C6) is
not part of the F01–F23 register and is not double-counted here. Its content
is reconciled into the remediated `report.md` and mapped onto the findings as
follows:

| Corrections table row | Reconciled into |
| --- | --- |
| C1 (`.PIC` count) | F18 / COCO-Q003-F018, and COCO-Q001-F006 |
| C2 (1985 boot sequence) | F15 / COCO-Q003-F015 |
| C3 (1985 requirements) | F16 / COCO-Q003-F016 |
| C4 (catalogue gap) | F20 / COCO-Q003-F020 |
| C5 ("strongly recommended") | F22 / COCO-Q003-F022 |
| C6 (media not retained) | superseded: the images were retained and re-verified in this campaign |

## 6. Overlapping technical and historical findings

The two reviews examined the same producer material from different angles and
overlap in three places. Each overlap is counted once.

| Overlap | Technical | Historical | Counted as |
| --- | --- | --- | --- |
| `.PIC` sample count wrong | COCO-Q001-F006 | F18 | one defect; F18 marked `DUPLICATE` of COCO-Q001-F006 |
| `.PIC` size confirmed | COCO-Q001-F008 | F17 | one confirmation; both recorded but only F17 counted as verified-only |
| `.FIL` marker observation | COCO-Q001-F007 | F19 | one shared observation; F007 carries the wider range, F019 the confirmed records |
| media hashes | (technical, section 7) | F07 | one verification recorded twice |
| registry rows | none | F21 | historical only |

## 7. Claims this addendum does not make

- It does not claim the qualifications were wrong about the material. Their
  substantive findings stand, and the remediation in this campaign accepts
  almost all of them.
- It does not re-review either qualification. It corrects two factual
  statements about review *metadata*, one identifier convention and one
  severity/verdict normalisation.
- It does not make the producer's own remediation an independent
  qualification. **Independent requalification of the remediated material
  remains necessary.**
