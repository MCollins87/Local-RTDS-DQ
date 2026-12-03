# RTDS validation rules

## RTDS-DQ-001: Invalid treatment modality

### Status

Implemented locally and pending comparison with the NDRS Batch Report.

### Dataset

CSV2 Prescription

### Field

`RADIOTHERAPY_TREATMENT_MODALITY`

### Severity

Critical

### Rule

For non-QC patients the treatment modality must contain one of the following values:

- `1`: external beam radiotherapy
- `2`: brachytherapy

Blank values, legacy RTDS values and any value other than `1` or `2` are invalid.

The rule reports one finding per affected patient, regardless of how many CSV2 exposure rows contain the invalid value.

Where a patient has more than one invalid modality value, all distinct invalid values are included in the finding.

### November 2026 validation benchmark

The November 2026 CSV2 extract contains 284 invalid rows:

- `Benign`: 190 rows
- blank: 77 rows
- `Cat 1 or 2`: 15 rows
- `Cat 3`: 2 rows

November 2026 validation result: 284 source rows affecting 10 patients.

### ARIA correction guidance

Review the treatment modality associated with the affected treatment episode or prescription.

The valid RTDS v6 values are:

- `1`: external beam radiotherapy
- `2`: brachytherapy

Text values including `Benign`, `Cat 1 or 2` and `Cat 3` are legacy values from the previous use of this field and must be replaced with the correct RTDS v6 modality.

---

## RTDS-DQ-002: Invalid RTDS identifier linkage

### Status

Draft - implementation pending.

### Dataset

CSV2 Prescription

### Fields

- `RADIOTHERAPY_EPISODE_IDENTIFIER`
- `RADIOTHERAPY_PRESCRIPTION_IDENTIFIER`
- `RADIOTHERAPY_PLAN_IDENTIFIER`
- `RADIOTHERAPY_EXPOSURE_IDENTIFIER`

### Severity

Critical

### Rule

For non-QC patients, each derived RTDS identifier must start with `RHU.`.

The rule reports one finding per affected patient and identifies which identifier levels failed.

A patient is considered a QC patient when `LOCAL_PATIENT_IDENTIFIER`, after removal of surrounding whitespace, starts with `z`. The comparison is case-insensitive.

QC patients are excluded from this linkage rule.

### November 2026 validation benchmark

Before applying the QC exclusion, 298 CSV2 rows have a complete identifier-chain failure:

- episode identifier invalid;
- prescription identifier invalid;
- plan identifier invalid;
- exposure identifier invalid.

No partial identifier-chain failures were observed in the November extract.

November 2026 validation result before QC exclusion:

- 298 rows had complete identifier-chain failure.
- No partial identifier-chain failures were observed.

After applying the QC-patient exclusion:

- 233 source rows were excluded as QC activity;
- 65 source rows remained reportable;
- the 65 rows represented 3 affected patients;
- all 3 reportable patients had complete Episode, Prescription, Plan and Exposure identifier failure.

### ARIA correction guidance

Review the ARIA configuration and naming used to establish the RTDS linkage.

Potential causes include:

- incorrect course numbering affecting linkage to the corresponding `DTT_n` and `RTT_n` pathway tasks;
- missing or incorrect pathway task numbering;
- plan names not following the required `A1`, `A2`, `A3` sequence within the course;
- other failure of the Varian RTDS report SQL to establish the episode, prescription, plan and exposure hierarchy.

Course numbers and A-plan numbers serve different purposes and must not be compared directly.

A course may legitimately contain multiple plans, for example:

- `A1`: primary treatment plan;
- `A2`: replan;
- `A3`: nodal boost or another additional plan.

## RTDS-DQ-003: Missing Decision to Treat date

### Status

### Status

Implemented and validated against the November 2026 ARIA and NDRS extracts.

The rule successfully identified non-QC patients where the derived RTDS Episode, Prescription, Plan and Exposure identifiers did not contain the expected `RHU.` prefix.

Following correction of the underlying ARIA linkage, fresh extraction produced 0 affected patients / 0 source rows. Subsequent NDRS validation confirmed that the malformed identifier-chain Critical errors had cleared.

### Dataset

CSV2 Prescription

### Field

`DECISION_TO_TREAT_DATE_RADIOTHERAPY_TREATMENT_EPISODE`

### Severity

Critical

### Rule

For non-QC patients, the Decision to Treat date must be populated.

A patient is considered a QC patient when `LOCAL_PATIENT_IDENTIFIER`, after trimming whitespace, starts with `z`. The comparison is case-insensitive.

The rule reports one finding per affected patient and includes the number of contributing CSV2 source rows.

### November 2026 validation

Before source correction:

- 14 affected patients;
- 76 contributing CSV2 rows.

The locally identified patient population reconciled with the NDRS Critical `decisiontotreatdate: can't be blank` population.

After correcting the Decision to Treat dates in ARIA and generating fresh extracts:

- 0 affected patients;
- 0 contributing CSV2 rows.

A subsequent NDRS validation contained no remaining Critical missing Decision to Treat errors.

### Limitation

This rule checks only whether the Decision to Treat date is missing.

It does not implement the separate NDRS Warning rules concerning relationships between Decision to Treat, ECAD, referral date, planning date and radiotherapy priority.

## RTDS-DQ-004: X654 without a radiotherapy delivery OPCS code

### Status

Implemented and validated against the November 2026 ARIA extracts.

NDRS post-correction confirmation: pending final review of the latest Batch Report.

### Dataset

CSV1 Attendance

### Field

`RADIOTHERAPY_ATTENDANCE_PROCEDURE_OPCS`

### Severity

Critical

### Rule

Where the attendance OPCS field contains `X654`, it must also contain at least one of the following radiotherapy delivery OPCS codes:

- `Y911` to `Y919`
- `O441`
- `O442`
- `O448`
- `O449`
- `A107`

OPCS values are treated as semicolon-separated codes. Surrounding whitespace is removed and comparisons are case-insensitive.

Blank attendance OPCS values are not detected by this rule because the rule applies only where `X654` is present.

The rule reports one finding per affected patient and includes the number of contributing attendance rows.

### November 2026 validation

Before source correction:

- 6 affected patients;
- 44 affected CSV1 attendance rows.

The local rule reconciled exactly with the corresponding NDRS Critical
`att_opcs_procs` population.

After correcting the attendance OPCS coding in ARIA and generating fresh extracts:

- 0 affected patients;
- 0 contributing CSV1 attendance rows.

The subsequent NDRS Batch Report contained no remaining Critical errors for
X654 without an associated permitted delivery OPCS code.

Remaining blank `att_opcs_procs` errors relate to separate unresolved
CPOD/linkage cases and are outside the scope of RTDS-DQ-004.

### ARIA correction

Review the affected treatment attendance in Activity Capture.

Confirm that `X654` is accompanied by the appropriate radiotherapy delivery OPCS code for the treatment delivered.

Where the issue occurs repeatedly for the same treatment activity, review the ARIA activity configuration and automatic procedure-code assignment rather than correcting each attendance as an isolated issue.

### Limitation

This rule does not identify:

- blank attendance OPCS values;
- attendances where `X654` itself is missing;
- attendance/exposure linkage failures;
- whether the selected delivery code is clinically correct for the technique delivered.

## RTDS-DQ-005: Missing Administrative Category

### Status

Implemented and validated against the November 2026 ARIA and NDRS extracts.

### Dataset

CSV1 Attendance

### Field

`ADMINISTRATIVE_CATEGORY_CODE_RADIOTHERAPY`

### Severity

Critical

### Rule

For non-QC patients, the Administrative Category must be populated.

A patient is considered a QC patient when `LOCAL_PATIENT_IDENTIFIER`, after trimming surrounding whitespace, starts with `z`. The comparison is case-insensitive.

The rule reports one finding per affected patient and includes the number of contributing CSV1 attendance rows.

This rule checks only whether Administrative Category is blank. It does not currently validate whether a populated Administrative Category contains a permitted RTDS value.

### November 2026 validation

Initial local validation identified:

- 11 affected patients;
- 39 contributing CSV1 attendance rows.

Following correction of Administrative Category at source in ARIA and generation of fresh RTDS extracts, the result fell to:

- 2 affected patients;
- 30 contributing CSV1 attendance rows.

The two remaining patients are the known Cervix Plan of the Day (CPOD) cases.

The subsequent NDRS Batch Report confirmed that the only remaining Critical `privatepatientind: can't be blank` errors relate to those same two CPOD patients.

The remaining CPOD Administrative Category behaviour is being treated as a separate implementation issue while the appropriate RTDS coding for CPOD is clarified.

### ARIA correction guidance

For an ordinary treatment record, review the affected patient's Administrative Category in ARIA and populate the appropriate value at source.

After correction:

1. re-run the ARIA RTDS Attendance extract;
2. re-run the local validator;
3. confirm that RTDS-DQ-005 no longer reports the affected patient;
4. validate the fresh extract through NDRS.

### Limitation

This rule does not:

- validate whether a populated Administrative Category contains a nationally permitted value;
- determine the appropriate Administrative Category for a patient;
- attempt to correct Administrative Category automatically;
- resolve the remaining CPOD-specific coding issue.

The two known CPOD cases should not be changed solely to make this validation rule pass while the appropriate RTDS implementation is still being established.

### November 2026 validation

### November 2026 validation

Before source correction:

- 5 affected patients;
- 89 contributing CSV2 source rows.

Following correction of Anatomical Treatment Site at source in ARIA and generation of fresh RTDS extracts:

- 0 affected patients;
- 0 contributing CSV2 source rows.

The subsequent NDRS Batch Report contained no remaining Critical missing
Anatomical Treatment Site errors.

This completed the validation cycle from local detection through source
correction and independent NDRS confirmation.