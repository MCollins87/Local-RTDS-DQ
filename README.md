# Local RTDS Data Quality Validator

A local pre-submission data quality validation tool for Radiotherapy Dataset (RTDS) submissions from ARIA.

## Purpose

The Local RTDS Data Quality Validator is intended to identify common RTDS data quality issues before monthly submission to NDRS.

The tool supports a weekly quality assurance workflow, allowing data issues to be identified and corrected in ARIA throughout the reporting month rather than being concentrated at month end.

The validator is intended to complement, not replace, the official NDRS validation process.

## Objectives

- Validate ARIA RTDS CSV1 Attendance and CSV2 Prescription extracts.
- Identify common and locally actionable data quality issues.
- Provide patient/course-level information to support investigation.
- Provide practical ARIA guidance for correcting identified issues.
- Allow issues to be corrected incrementally during the reporting month.
- Reduce the operational workload associated with month-end RTDS validation.

## Scope

Initial development will focus on validation rules that:

1. can be reliably determined from the standard ARIA RTDS CSV extracts;
2. correspond to known NDRS or local data quality issues;
3. have a defined correction process in ARIA.

Validation rules will be introduced incrementally and tested against known NDRS validation results.

## Data Sources

The validator is designed to process:

- RTDS UK - CSV1 Attendance
- RTDS UK - CSV2 Prescription

### Data separation

RTDS data must be stored separately from the application source code.

Patient-identifiable or potentially patient-identifiable RTDS extracts, NDRS error reports, generated reports, and test datasets must not be stored within this repository.

The application will receive input and output locations through external configuration rather than relying on fixed filesystem paths. Local development data should be stored in an appropriate controlled location outside the Git repository and outside cloud-synchronised storage.

This separation is intentional to reduce the risk of patient-identifiable information being committed to source control.

### Configuration

Application configuration is provided through environment variables rather than being hard-coded into the application.

The following variables are currently required:

| Variable | Purpose |
| --- | --- |
| `RTDS_DQ_INPUT_DIR` | Directory containing RTDS input files to be validated |
| `RTDS_DQ_OUTPUT_DIR` | Directory where generated data quality reports will be written |

For local development, these may point to directories outside the repository, for example:

- `RTDS_DQ_INPUT_DIR=C:\RTDS-DQ-Test\input`
- `RTDS_DQ_OUTPUT_DIR=C:\RTDS-DQ-Test\output`

Environment-specific paths must not be committed to the repository.

## Validation Sources

Validation rules are derived from:

- NDRS DAPB0111 RTDS Technical Guide v6.0.2
- Varian UK Guidance Notes for ARIA & v6 RTDS
- Local PHU RTDS work instructions
- Observed NDRS validation results

## Development Approach

Validation rules are implemented incrementally.

Each rule should document:

- the RTDS field being validated;
- the validation condition;
- severity;
- source/reference for the rule;
- expected output;
- ARIA correction guidance;
- test cases;
- known exceptions or limitations.

Rules should be validated against known NDRS results wherever possible.

## Important

This tool is a local quality assurance aid.

It is not an implementation of the complete NDRS validation process and does not replace validation performed by NDRS when RTDS data is submitted.