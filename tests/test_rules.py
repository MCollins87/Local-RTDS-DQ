"""Tests for RTDS data-quality validation rules."""

import pandas as pd

from rtds_dq.rules import (
    find_invalid_identifier_linkage,
    find_invalid_treatment_modality,
    find_missing_administrative_category,
    find_missing_anatomical_treatment_site,
    find_missing_decision_to_treat_date,
    find_missing_delivery_opcs,
)


def make_identifier_row(
    local_patient_identifier: str = "P001",
    trust_patient_identifier: str = "1001",
    episode_identifier: str = "RHU.1001.2001",
    prescription_identifier: str = "RHU.1001.2001.3001",
    plan_identifier: str = "RHU.1001.2001.3001.4001",
    exposure_identifier: str = "RHU.1001.2001.3001.4001.5001",
) -> dict[str, str]:
    """Return a synthetic CSV2 row for identifier-linkage tests."""
    return {
        "LOCAL_PATIENT_IDENTIFIER": local_patient_identifier,
        "TRUST_INTERNAL_SYSTEM_PATIENT_ID": trust_patient_identifier,
        "RADIOTHERAPY_EPISODE_IDENTIFIER": episode_identifier,
        "RADIOTHERAPY_PRESCRIPTION_IDENTIFIER": (prescription_identifier),
        "RADIOTHERAPY_PLAN_IDENTIFIER": plan_identifier,
        "RADIOTHERAPY_EXPOSURE_IDENTIFIER": exposure_identifier,
    }


def test_dq001_returns_no_findings_for_valid_modalities():
    prescription = pd.DataFrame(
        {
            "LOCAL_PATIENT_IDENTIFIER": ["P001", "P002"],
            "TRUST_INTERNAL_SYSTEM_PATIENT_ID": ["1001", "1002"],
            "RADIOTHERAPY_TREATMENT_MODALITY": ["1", "2"],
        }
    )

    findings = find_invalid_treatment_modality(prescription)

    assert findings == []


def test_dq001_flags_invalid_modality():
    prescription = pd.DataFrame(
        {
            "LOCAL_PATIENT_IDENTIFIER": ["P001"],
            "TRUST_INTERNAL_SYSTEM_PATIENT_ID": ["1001"],
            "RADIOTHERAPY_TREATMENT_MODALITY": ["Benign"],
        }
    )

    findings = find_invalid_treatment_modality(prescription)

    assert len(findings) == 1
    assert findings[0].rule_id == "RTDS-DQ-001"
    assert findings[0].severity == "Critical"
    assert findings[0].local_patient_identifier == "P001"
    assert findings[0].observed_values == "Benign"
    assert findings[0].source_row_count == 1


def test_dq001_flags_blank_modality():
    prescription = pd.DataFrame(
        {
            "LOCAL_PATIENT_IDENTIFIER": ["P001"],
            "TRUST_INTERNAL_SYSTEM_PATIENT_ID": ["1001"],
            "RADIOTHERAPY_TREATMENT_MODALITY": [None],
        }
    )

    findings = find_invalid_treatment_modality(prescription)

    assert len(findings) == 1
    assert findings[0].observed_values == "<BLANK>"


def test_dq001_groups_repeated_rows_by_patient():
    prescription = pd.DataFrame(
        {
            "LOCAL_PATIENT_IDENTIFIER": [
                "P001",
                "P001",
                "P001",
            ],
            "TRUST_INTERNAL_SYSTEM_PATIENT_ID": [
                "1001",
                "1001",
                "1001",
            ],
            "RADIOTHERAPY_TREATMENT_MODALITY": [
                "Benign",
                "Benign",
                None,
            ],
        }
    )

    findings = find_invalid_treatment_modality(prescription)

    assert len(findings) == 1
    assert findings[0].observed_values == "<BLANK>; Benign"
    assert findings[0].source_row_count == 3


def test_dq001_reports_separate_patients():
    prescription = pd.DataFrame(
        {
            "LOCAL_PATIENT_IDENTIFIER": ["P001", "P002"],
            "TRUST_INTERNAL_SYSTEM_PATIENT_ID": ["1001", "1002"],
            "RADIOTHERAPY_TREATMENT_MODALITY": [
                "Benign",
                "Cat 3",
            ],
        }
    )

    findings = find_invalid_treatment_modality(prescription)

    assert len(findings) == 2
    assert {finding.local_patient_identifier for finding in findings} == {
        "P001",
        "P002",
    }


def test_dq001_excludes_qc_patient():
    prescription = pd.DataFrame(
        {
            "LOCAL_PATIENT_IDENTIFIER": ["  ZQC001  "],
            "TRUST_INTERNAL_SYSTEM_PATIENT_ID": ["1001"],
            "RADIOTHERAPY_TREATMENT_MODALITY": ["Benign"],
        }
    )

    findings = find_invalid_treatment_modality(prescription)

    assert findings == []


def test_dq002_returns_no_findings_for_valid_identifier_chain():
    prescription = pd.DataFrame([make_identifier_row()])

    findings = find_invalid_identifier_linkage(prescription)

    assert findings == []


def test_dq002_flags_complete_identifier_chain_failure():
    prescription = pd.DataFrame(
        [
            make_identifier_row(
                episode_identifier=".1001.2001",
                prescription_identifier=".1001.2001.3001",
                plan_identifier=".1001.2001.3001.4001",
                exposure_identifier=".1001.2001.3001.4001.5001",
            )
        ]
    )

    findings = find_invalid_identifier_linkage(prescription)

    assert len(findings) == 1
    assert findings[0].rule_id == "RTDS-DQ-002"
    assert findings[0].severity == "Critical"
    assert findings[0].observed_values == ("Episode; Prescription; Plan; Exposure")
    assert findings[0].source_row_count == 1


def test_dq002_flags_partial_identifier_failure():
    prescription = pd.DataFrame(
        [
            make_identifier_row(
                plan_identifier=".1001.2001.3001.4001",
            )
        ]
    )

    findings = find_invalid_identifier_linkage(prescription)

    assert len(findings) == 1
    assert findings[0].observed_values == "Plan"


def test_dq002_excludes_lowercase_z_qc_patient():
    prescription = pd.DataFrame(
        [
            make_identifier_row(
                local_patient_identifier="zQC001",
                episode_identifier="invalid",
                prescription_identifier="invalid",
                plan_identifier="invalid",
                exposure_identifier="invalid",
            )
        ]
    )

    findings = find_invalid_identifier_linkage(prescription)

    assert findings == []


def test_dq002_excludes_uppercase_z_qc_patient():
    prescription = pd.DataFrame(
        [
            make_identifier_row(
                local_patient_identifier="ZQC001",
                episode_identifier="invalid",
                prescription_identifier="invalid",
                plan_identifier="invalid",
                exposure_identifier="invalid",
            )
        ]
    )

    findings = find_invalid_identifier_linkage(prescription)

    assert findings == []


def test_dq002_trims_qc_patient_identifier_before_exclusion():
    prescription = pd.DataFrame(
        [
            make_identifier_row(
                local_patient_identifier="  zQC001  ",
                episode_identifier="invalid",
                prescription_identifier="invalid",
                plan_identifier="invalid",
                exposure_identifier="invalid",
            )
        ]
    )

    findings = find_invalid_identifier_linkage(prescription)

    assert findings == []


def test_dq002_groups_repeated_invalid_rows_by_patient():
    invalid_row = make_identifier_row(
        episode_identifier="invalid",
        prescription_identifier="invalid",
        plan_identifier="invalid",
        exposure_identifier="invalid",
    )

    prescription = pd.DataFrame(
        [
            invalid_row,
            invalid_row,
            invalid_row,
        ]
    )

    findings = find_invalid_identifier_linkage(prescription)

    assert len(findings) == 1
    assert findings[0].source_row_count == 3


def test_dq003_returns_no_findings_when_decision_date_present():
    prescription = pd.DataFrame(
        {
            "LOCAL_PATIENT_IDENTIFIER": ["P001"],
            "TRUST_INTERNAL_SYSTEM_PATIENT_ID": ["1001"],
            "DECISION_TO_TREAT_DATE_RADIOTHERAPY_TREATMENT_EPISODE": ["2026-11-01"],
        }
    )

    findings = find_missing_decision_to_treat_date(prescription)

    assert findings == []


def test_dq003_flags_missing_decision_date():
    prescription = pd.DataFrame(
        {
            "LOCAL_PATIENT_IDENTIFIER": ["P001"],
            "TRUST_INTERNAL_SYSTEM_PATIENT_ID": ["1001"],
            "DECISION_TO_TREAT_DATE_RADIOTHERAPY_TREATMENT_EPISODE": [None],
        }
    )

    findings = find_missing_decision_to_treat_date(prescription)

    assert len(findings) == 1
    assert findings[0].rule_id == "RTDS-DQ-003"
    assert findings[0].severity == "Critical"
    assert findings[0].observed_values == "<BLANK>"


def test_dq003_excludes_qc_patient():
    prescription = pd.DataFrame(
        {
            "LOCAL_PATIENT_IDENTIFIER": ["  ZQC001  "],
            "TRUST_INTERNAL_SYSTEM_PATIENT_ID": ["1001"],
            "DECISION_TO_TREAT_DATE_RADIOTHERAPY_TREATMENT_EPISODE": [None],
        }
    )

    findings = find_missing_decision_to_treat_date(prescription)

    assert findings == []


def test_dq004_passes_when_x654_has_delivery_code():
    attendance = pd.DataFrame(
        {
            "LOCAL_PATIENT_IDENTIFIER": ["P001"],
            "TRUST_INTERNAL_SYSTEM_PATIENT_ID": ["1001"],
            "RADIOTHERAPY_ATTENDANCE_PROCEDURE_OPCS": ["X654;Y914"],
        }
    )

    findings = find_missing_delivery_opcs(attendance)

    assert findings == []


def test_dq004_flags_x654_without_delivery_code():
    attendance = pd.DataFrame(
        {
            "LOCAL_PATIENT_IDENTIFIER": ["P001"],
            "TRUST_INTERNAL_SYSTEM_PATIENT_ID": ["1001"],
            "RADIOTHERAPY_ATTENDANCE_PROCEDURE_OPCS": ["X654"],
        }
    )

    findings = find_missing_delivery_opcs(attendance)

    assert len(findings) == 1
    assert findings[0].rule_id == "RTDS-DQ-004"
    assert findings[0].severity == "Critical"
    assert findings[0].source_row_count == 1


def test_dq004_does_not_flag_blank_opcs():
    attendance = pd.DataFrame(
        {
            "LOCAL_PATIENT_IDENTIFIER": ["P001"],
            "TRUST_INTERNAL_SYSTEM_PATIENT_ID": ["1001"],
            "RADIOTHERAPY_ATTENDANCE_PROCEDURE_OPCS": [None],
        }
    )

    findings = find_missing_delivery_opcs(attendance)

    assert findings == []


def test_dq004_accepts_each_valid_delivery_code():
    for delivery_code in [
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
    ]:
        attendance = pd.DataFrame(
            {
                "LOCAL_PATIENT_IDENTIFIER": ["P001"],
                "TRUST_INTERNAL_SYSTEM_PATIENT_ID": ["1001"],
                "RADIOTHERAPY_ATTENDANCE_PROCEDURE_OPCS": [f"X654;{delivery_code}"],
            }
        )

        findings = find_missing_delivery_opcs(attendance)

        assert findings == []


def test_dq004_parses_codes_case_insensitively_and_trims_whitespace():
    attendance = pd.DataFrame(
        {
            "LOCAL_PATIENT_IDENTIFIER": ["P001"],
            "TRUST_INTERNAL_SYSTEM_PATIENT_ID": ["1001"],
            "RADIOTHERAPY_ATTENDANCE_PROCEDURE_OPCS": [" x654 ; y914 "],
        }
    )

    findings = find_missing_delivery_opcs(attendance)

    assert findings == []


def test_dq004_groups_multiple_attendances_by_patient():
    attendance = pd.DataFrame(
        {
            "LOCAL_PATIENT_IDENTIFIER": [
                "P001",
                "P001",
                "P001",
            ],
            "TRUST_INTERNAL_SYSTEM_PATIENT_ID": [
                "1001",
                "1001",
                "1001",
            ],
            "RADIOTHERAPY_ATTENDANCE_PROCEDURE_OPCS": [
                "X654",
                "X654",
                "X654;Y914",
            ],
        }
    )

    findings = find_missing_delivery_opcs(attendance)

    assert len(findings) == 1
    assert findings[0].source_row_count == 2


def test_dq005_returns_no_findings_when_administrative_category_present():
    attendance = pd.DataFrame(
        {
            "LOCAL_PATIENT_IDENTIFIER": ["P001"],
            "TRUST_INTERNAL_SYSTEM_PATIENT_ID": ["1001"],
            "ADMINISTRATIVE_CATEGORY_CODE_RADIOTHERAPY": ["01"],
        }
    )

    findings = find_missing_administrative_category(attendance)

    assert findings == []


def test_dq005_flags_missing_administrative_category():
    attendance = pd.DataFrame(
        {
            "LOCAL_PATIENT_IDENTIFIER": ["P001"],
            "TRUST_INTERNAL_SYSTEM_PATIENT_ID": ["1001"],
            "ADMINISTRATIVE_CATEGORY_CODE_RADIOTHERAPY": [None],
        }
    )

    findings = find_missing_administrative_category(attendance)

    assert len(findings) == 1
    assert findings[0].rule_id == "RTDS-DQ-005"
    assert findings[0].severity == "Critical"
    assert findings[0].observed_values == "<BLANK>"


def test_dq005_excludes_qc_patient():
    attendance = pd.DataFrame(
        {
            "LOCAL_PATIENT_IDENTIFIER": ["  ZQC001  "],
            "TRUST_INTERNAL_SYSTEM_PATIENT_ID": ["1001"],
            "ADMINISTRATIVE_CATEGORY_CODE_RADIOTHERAPY": [None],
        }
    )

    findings = find_missing_administrative_category(attendance)

    assert findings == []


def test_dq006_returns_no_findings_when_anatomical_site_present():
    prescription = pd.DataFrame(
        {
            "LOCAL_PATIENT_IDENTIFIER": ["P001"],
            "TRUST_INTERNAL_SYSTEM_PATIENT_ID": ["1001"],
            "ANATOMICAL_TREATMENT_SITE_RADIOTHERAPY": ["Z92.1"],
        }
    )

    findings = find_missing_anatomical_treatment_site(prescription)

    assert findings == []


def test_dq006_flags_missing_anatomical_treatment_site():
    prescription = pd.DataFrame(
        {
            "LOCAL_PATIENT_IDENTIFIER": ["P001"],
            "TRUST_INTERNAL_SYSTEM_PATIENT_ID": ["1001"],
            "ANATOMICAL_TREATMENT_SITE_RADIOTHERAPY": [None],
        }
    )

    findings = find_missing_anatomical_treatment_site(prescription)

    assert len(findings) == 1
    assert findings[0].rule_id == "RTDS-DQ-006"
    assert findings[0].severity == "Critical"
    assert findings[0].observed_values == "<BLANK>"


def test_dq006_excludes_qc_patient():
    prescription = pd.DataFrame(
        {
            "LOCAL_PATIENT_IDENTIFIER": ["  ZQC001  "],
            "TRUST_INTERNAL_SYSTEM_PATIENT_ID": ["1001"],
            "ANATOMICAL_TREATMENT_SITE_RADIOTHERAPY": [None],
        }
    )

    findings = find_missing_anatomical_treatment_site(prescription)

    assert findings == []
