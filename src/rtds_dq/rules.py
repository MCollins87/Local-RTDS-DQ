"""RTDS data-quality validation rules."""

from dataclasses import dataclass

import pandas as pd

VALID_TREATMENT_MODALITIES = {"1", "2"}

LOCAL_PATIENT_IDENTIFIER_COLUMN = "LOCAL_PATIENT_IDENTIFIER"
TRUST_PATIENT_IDENTIFIER_COLUMN = "TRUST_INTERNAL_SYSTEM_PATIENT_ID"
TREATMENT_MODALITY_COLUMN = "RADIOTHERAPY_TREATMENT_MODALITY"
DECISION_TO_TREAT_DATE_COLUMN = "DECISION_TO_TREAT_DATE_RADIOTHERAPY_TREATMENT_EPISODE"
ADMINISTRATIVE_CATEGORY_COLUMN = "ADMINISTRATIVE_CATEGORY_CODE_RADIOTHERAPY"
ANATOMICAL_TREATMENT_SITE_COLUMN = "ANATOMICAL_TREATMENT_SITE_RADIOTHERAPY"

IDENTIFIER_COLUMNS = {
    "Episode": "RADIOTHERAPY_EPISODE_IDENTIFIER",
    "Prescription": "RADIOTHERAPY_PRESCRIPTION_IDENTIFIER",
    "Plan": "RADIOTHERAPY_PLAN_IDENTIFIER",
    "Exposure": "RADIOTHERAPY_EXPOSURE_IDENTIFIER",
}

EXPECTED_IDENTIFIER_PREFIX = "RHU."
QC_PATIENT_PREFIX = "z"

ATTENDANCE_OPCS_COLUMN = "RADIOTHERAPY_ATTENDANCE_PROCEDURE_OPCS"
EXTERNAL_BEAM_FRACTION_CODE = "X654"
VALID_DELIVERY_OPCS_CODES = {
    "Y911",
    "Y912",
    "Y913",
    "Y914",
    "Y915",
    "Y916",
    "Y917",
    "Y918",
    "Y919",
    "O441",
    "O442",
    "O448",
    "O449",
    "A107",
}


@dataclass(frozen=True)
class ValidationFinding:
    """A patient-level RTDS data-quality finding."""

    rule_id: str
    severity: str
    local_patient_identifier: str
    trust_internal_system_patient_id: str
    issue: str
    observed_values: str
    source_row_count: int


def normalise_text(series: pd.Series) -> pd.Series:
    """Return trimmed string values, replacing missing values with blanks."""
    return series.fillna("").astype(str).str.strip()


def is_qc_patient(dataframe: pd.DataFrame) -> pd.Series:
    """Return whether each row represents a QC patient."""
    local_identifier = normalise_text(dataframe[LOCAL_PATIENT_IDENTIFIER_COLUMN])

    return local_identifier.str.lower().str.startswith(QC_PATIENT_PREFIX)


def parse_opcs_codes(value: object) -> set[str]:
    """Return normalised OPCS codes from a semicolon-seperated RTDS value."""
    if pd.isna(value):
        return set()
    return {code.strip().upper() for code in str(value).split(";") if code.strip()}


def find_invalid_treatment_modality(
    prescription: pd.DataFrame,
) -> list[ValidationFinding]:
    """Return one DQ-001 finding per non-QC patient with an invalid modality."""
    modality = normalise_text(prescription[TREATMENT_MODALITY_COLUMN])

    invalid_modality = ~modality.isin(VALID_TREATMENT_MODALITIES)
    reportable_rows = invalid_modality & ~is_qc_patient(prescription)

    invalid_rows = prescription.loc[reportable_rows].copy()

    invalid_rows["_NORMALISED_MODALITY"] = modality.loc[invalid_rows.index].replace(
        "", "<BLANK>"
    )

    if invalid_rows.empty:
        return []

    findings: list[ValidationFinding] = []

    grouped = invalid_rows.groupby(
        [
            LOCAL_PATIENT_IDENTIFIER_COLUMN,
            TRUST_PATIENT_IDENTIFIER_COLUMN,
        ],
        dropna=False,
        sort=True,
    )

    for (
        local_patient_identifier,
        trust_internal_system_patient_id,
    ), patient_rows in grouped:
        observed_values = sorted(patient_rows["_NORMALISED_MODALITY"].unique())

        findings.append(
            ValidationFinding(
                rule_id="RTDS-DQ-001",
                severity="Critical",
                local_patient_identifier=(
                    ""
                    if pd.isna(local_patient_identifier)
                    else str(local_patient_identifier).strip()
                ),
                trust_internal_system_patient_id=(
                    ""
                    if pd.isna(trust_internal_system_patient_id)
                    else str(trust_internal_system_patient_id).strip()
                ),
                issue=(
                    "Treatment modality must be 1 (external beam) or 2 (brachytherapy)."
                ),
                observed_values="; ".join(observed_values),
                source_row_count=len(patient_rows),
            )
        )

    return findings


def find_invalid_identifier_linkage(
    prescription: pd.DataFrame,
) -> list[ValidationFinding]:
    """Return one DQ-002 finding per non-QC patient with invalid identifiers."""
    is_qc = is_qc_patient(prescription)

    invalid_identifier_masks: dict[str, pd.Series] = {}

    for identifier_level, column in IDENTIFIER_COLUMNS.items():
        values = normalise_text(prescription[column])

        invalid_identifier_masks[identifier_level] = ~values.str.startswith(
            EXPECTED_IDENTIFIER_PREFIX
        )

    invalid_identifier_frame = pd.DataFrame(
        invalid_identifier_masks,
        index=prescription.index,
    )

    has_invalid_identifier = invalid_identifier_frame.any(axis=1)

    reportable_rows = has_invalid_identifier & ~is_qc

    if not reportable_rows.any():
        return []

    invalid_rows = prescription.loc[reportable_rows].copy()

    for identifier_level in IDENTIFIER_COLUMNS:
        invalid_rows[f"_INVALID_{identifier_level.upper()}"] = (
            invalid_identifier_frame.loc[
                invalid_rows.index,
                identifier_level,
            ]
        )

    findings: list[ValidationFinding] = []

    grouped = invalid_rows.groupby(
        [
            LOCAL_PATIENT_IDENTIFIER_COLUMN,
            TRUST_PATIENT_IDENTIFIER_COLUMN,
        ],
        dropna=False,
        sort=True,
    )

    for (
        local_patient_identifier,
        trust_internal_system_patient_id,
    ), patient_rows in grouped:
        failed_levels = [
            identifier_level
            for identifier_level in IDENTIFIER_COLUMNS
            if patient_rows[f"_INVALID_{identifier_level.upper()}"].any()
        ]

        findings.append(
            ValidationFinding(
                rule_id="RTDS-DQ-002",
                severity="Critical",
                local_patient_identifier=(
                    ""
                    if pd.isna(local_patient_identifier)
                    else str(local_patient_identifier).strip()
                ),
                trust_internal_system_patient_id=(
                    ""
                    if pd.isna(trust_internal_system_patient_id)
                    else str(trust_internal_system_patient_id).strip()
                ),
                issue=(
                    "One or more derived RTDS identifiers do not "
                    "start with the expected RHU. prefix."
                ),
                observed_values="; ".join(failed_levels),
                source_row_count=len(patient_rows),
            )
        )

    return findings


def find_missing_decision_to_treat_date(
    prescription: pd.DataFrame,
) -> list[ValidationFinding]:
    """Return one DQ-003 finding per non-QC patient with a missing DTT date."""
    decision_date = normalise_text(prescription[DECISION_TO_TREAT_DATE_COLUMN])

    missing_date = decision_date.eq("")
    reportable_rows = missing_date & ~is_qc_patient(prescription)

    invalid_rows = prescription.loc[reportable_rows].copy()

    if invalid_rows.empty:
        return []

    findings: list[ValidationFinding] = []

    grouped = invalid_rows.groupby(
        [
            LOCAL_PATIENT_IDENTIFIER_COLUMN,
            TRUST_PATIENT_IDENTIFIER_COLUMN,
        ],
        dropna=False,
        sort=True,
    )

    for (
        local_patient_identifier,
        trust_internal_system_patient_id,
    ), patient_rows in grouped:
        findings.append(
            ValidationFinding(
                rule_id="RTDS-DQ-003",
                severity="Critical",
                local_patient_identifier=(
                    ""
                    if pd.isna(local_patient_identifier)
                    else str(local_patient_identifier).strip()
                ),
                trust_internal_system_patient_id=(
                    ""
                    if pd.isna(trust_internal_system_patient_id)
                    else str(trust_internal_system_patient_id).strip()
                ),
                issue="Decision to Treat date is missing.",
                observed_values="<BLANK>",
                source_row_count=len(patient_rows),
            )
        )

    return findings


def find_missing_delivery_opcs(
    attendance: pd.DataFrame,
) -> list[ValidationFinding]:
    """Return one DQ-004 finding per patient missing a delivery OPCS code."""
    findings_rows: list[int] = []

    for index, value in attendance[ATTENDANCE_OPCS_COLUMN].items():
        codes = parse_opcs_codes(value)

        has_x654 = EXTERNAL_BEAM_FRACTION_CODE in codes
        has_delivery_code = bool(codes & VALID_DELIVERY_OPCS_CODES)

        if has_x654 and not has_delivery_code:
            findings_rows.append(index)

    if not findings_rows:
        return []

    invalid_rows = attendance.loc[findings_rows].copy()

    findings: list[ValidationFinding] = []

    grouped = invalid_rows.groupby(
        [
            LOCAL_PATIENT_IDENTIFIER_COLUMN,
            TRUST_PATIENT_IDENTIFIER_COLUMN,
        ],
        dropna=False,
        sort=True,
    )

    for (
        local_patient_identifier,
        trust_internal_system_patient_id,
    ), patient_rows in grouped:
        findings.append(
            ValidationFinding(
                rule_id="RTDS-DQ-004",
                severity="Critical",
                local_patient_identifier=(
                    ""
                    if pd.isna(local_patient_identifier)
                    else str(local_patient_identifier).strip()
                ),
                trust_internal_system_patient_id=(
                    ""
                    if pd.isna(trust_internal_system_patient_id)
                    else str(trust_internal_system_patient_id).strip()
                ),
                issue=(
                    "X654 is present without an associated "
                    "radiotherapy delivery OPCS code."
                ),
                observed_values="X654",
                source_row_count=len(patient_rows),
            )
        )

    return findings


def find_missing_administrative_category(
    attendance: pd.DataFrame,
) -> list[ValidationFinding]:
    """Return one DQ-005 finding per non-QC patient with a missing administrative category."""
    administrative_category = normalise_text(attendance[ADMINISTRATIVE_CATEGORY_COLUMN])

    missing_category = administrative_category.eq("")
    reportable_rows = missing_category & ~is_qc_patient(attendance)

    invalid_rows = attendance.loc[reportable_rows].copy()

    if invalid_rows.empty:
        return []

    findings: list[ValidationFinding] = []

    grouped = invalid_rows.groupby(
        [
            LOCAL_PATIENT_IDENTIFIER_COLUMN,
            TRUST_PATIENT_IDENTIFIER_COLUMN,
        ],
        dropna=False,
        sort=True,
    )

    for (
        local_patient_identifier,
        trust_internal_system_patient_id,
    ), patient_rows in grouped:
        findings.append(
            ValidationFinding(
                rule_id="RTDS-DQ-005",
                severity="Critical",
                local_patient_identifier=(
                    ""
                    if pd.isna(local_patient_identifier)
                    else str(local_patient_identifier).strip()
                ),
                trust_internal_system_patient_id=(
                    ""
                    if pd.isna(trust_internal_system_patient_id)
                    else str(trust_internal_system_patient_id).strip()
                ),
                issue="Administrative category is missing.",
                observed_values="<BLANK>",
                source_row_count=len(patient_rows),
            )
        )

    return findings


def find_missing_anatomical_treatment_site(
    prescription: pd.DataFrame,
) -> list[ValidationFinding]:
    """Return one DQ-006 finding per non-QC patient with a missing treatment site."""
    anatomical_site = normalise_text(prescription[ANATOMICAL_TREATMENT_SITE_COLUMN])

    missing_site = anatomical_site.eq("")
    reportable_rows = missing_site & ~is_qc_patient(prescription)

    invalid_rows = prescription.loc[reportable_rows].copy()

    if invalid_rows.empty:
        return []

    findings: list[ValidationFinding] = []

    grouped = invalid_rows.groupby(
        [
            LOCAL_PATIENT_IDENTIFIER_COLUMN,
            TRUST_PATIENT_IDENTIFIER_COLUMN,
        ],
        dropna=False,
        sort=True,
    )

    for (
        local_patient_identifier,
        trust_internal_system_patient_id,
    ), patient_rows in grouped:
        findings.append(
            ValidationFinding(
                rule_id="RTDS-DQ-006",
                severity="Critical",
                local_patient_identifier=(
                    ""
                    if pd.isna(local_patient_identifier)
                    else str(local_patient_identifier).strip()
                ),
                trust_internal_system_patient_id=(
                    ""
                    if pd.isna(trust_internal_system_patient_id)
                    else str(trust_internal_system_patient_id).strip()
                ),
                issue="Anatomical treatment site is missing.",
                observed_values="<BLANK>",
                source_row_count=len(patient_rows),
            )
        )

    return findings
