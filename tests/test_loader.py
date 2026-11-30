"""Tests for RTDS input-file discovery."""

from pathlib import Path

import pandas as pd
import pytest

from rtds_dq.loader import (
    CSV1_SIGNATURE_COLUMNS,
    CSV2_SIGNATURE_COLUMNS,
    RtdsInputFiles,
    classify_rtds_file,
    discover_rtds_files,
    format_coverage_date,
    get_attendance_coverage,
    get_prescription_coverage,
    load_rtds_data,
)


def write_csv_header(file_path: Path, columns: set[str]) -> None:
    """Create a synthetic CSV containing only a header row."""
    file_path.write_text(
        ",".join(sorted(columns)) + "\n",
        encoding="utf-8",
    )


def test_classify_csv1_from_signature_columns():
    result = classify_rtds_file(CSV1_SIGNATURE_COLUMNS)

    assert result == "csv1"


def test_classify_csv2_from_signature_columns():
    result = classify_rtds_file(CSV2_SIGNATURE_COLUMNS)

    assert result == "csv2"


def test_unrecognised_schema_returns_none():
    result = classify_rtds_file({"UNRELATED_COLUMN"})

    assert result is None


def test_ambiguous_schema_raises_error():
    columns = CSV1_SIGNATURE_COLUMNS | CSV2_SIGNATURE_COLUMNS

    with pytest.raises(RuntimeError, match="CSV schema is ambiguous"):
        classify_rtds_file(columns)


def test_discover_rtds_files_identifies_both_files(tmp_path):
    attendance_file = tmp_path / "attendance.csv"
    prescription_file = tmp_path / "prescription.csv"

    write_csv_header(attendance_file, CSV1_SIGNATURE_COLUMNS)
    write_csv_header(prescription_file, CSV2_SIGNATURE_COLUMNS)

    result = discover_rtds_files(tmp_path)

    assert result.attendance == attendance_file
    assert result.prescription == prescription_file


def test_discover_rtds_files_raises_when_input_directory_missing(tmp_path):
    missing_directory = tmp_path / "missing"

    with pytest.raises(
        RuntimeError,
        match="Configured input directory does not exist",
    ):
        discover_rtds_files(missing_directory)


def test_discover_rtds_files_raises_when_no_csv_files_exist(tmp_path):
    with pytest.raises(
        RuntimeError,
        match="No CSV files were found",
    ):
        discover_rtds_files(tmp_path)


def test_discover_rtds_files_raises_when_csv1_missing(tmp_path):
    write_csv_header(
        tmp_path / "prescription.csv",
        CSV2_SIGNATURE_COLUMNS,
    )

    with pytest.raises(
        RuntimeError,
        match="Expected exactly one CSV1 Attendance file, but found 0",
    ):
        discover_rtds_files(tmp_path)


def test_discover_rtds_files_raises_when_csv1_duplicated(tmp_path):
    write_csv_header(
        tmp_path / "attendance-one.csv",
        CSV1_SIGNATURE_COLUMNS,
    )
    write_csv_header(
        tmp_path / "attendance-two.csv",
        CSV1_SIGNATURE_COLUMNS,
    )
    write_csv_header(
        tmp_path / "prescription.csv",
        CSV2_SIGNATURE_COLUMNS,
    )

    with pytest.raises(
        RuntimeError,
        match="Expected exactly one CSV1 Attendance file, but found 2",
    ):
        discover_rtds_files(tmp_path)


def test_load_rtds_data_loads_and_parses_dates(tmp_path):
    attendance_file = tmp_path / "attendance.csv"
    prescription_file = tmp_path / "prescription.csv"

    attendance_file.write_text(
        "RADIOTHERAPY_ATTENDANCE_DATE_AND_TIME,NHS_NUMBER\n"
        "2026-11-02 08:05:02,1234567890\n",
        encoding="utf-8",
    )

    prescription_file.write_text(
        "TIME_AND_DATE_OF_EXPOSURE,NHS_NUMBER\n2026-10-01 07:43:59,1234567890\n",
        encoding="utf-8",
    )

    files = RtdsInputFiles(
        attendance=attendance_file,
        prescription=prescription_file,
    )

    result = load_rtds_data(files)

    assert len(result.attendance) == 1
    assert len(result.prescription) == 1
    assert str(result.attendance["NHS_NUMBER"].iloc[0]) == "1234567890"
    assert result.attendance["RADIOTHERAPY_ATTENDANCE_DATE_AND_TIME"].iloc[
        0
    ] == pd.Timestamp("2026-11-02 08:05:02")
    assert result.prescription["TIME_AND_DATE_OF_EXPOSURE"].iloc[0] == pd.Timestamp(
        "2026-10-01 07:43:59"
    )


def test_load_rtds_data_raises_when_attendance_is_empty(tmp_path):
    attendance_file = tmp_path / "attendance.csv"
    prescription_file = tmp_path / "prescription.csv"

    attendance_file.write_text(
        "RADIOTHERAPY_ATTENDANCE_DATE_AND_TIME,NHS_NUMBER\n",
        encoding="utf-8",
    )

    prescription_file.write_text(
        "TIME_AND_DATE_OF_EXPOSURE,NHS_NUMBER\n2026-10-01 07:43:59,1234567890\n",
        encoding="utf-8",
    )

    files = RtdsInputFiles(
        attendance=attendance_file,
        prescription=prescription_file,
    )

    with pytest.raises(
        RuntimeError,
        match="CSV1 Attendance contains no data rows",
    ):
        load_rtds_data(files)


def test_load_rtds_data_raises_when_prescription_is_empty(tmp_path):
    attendance_file = tmp_path / "attendance.csv"
    prescription_file = tmp_path / "prescription.csv"

    attendance_file.write_text(
        "RADIOTHERAPY_ATTENDANCE_DATE_AND_TIME,NHS_NUMBER\n"
        "2026-11-02 08:05:02,1234567890\n",
        encoding="utf-8",
    )

    prescription_file.write_text(
        "TIME_AND_DATE_OF_EXPOSURE,NHS_NUMBER\n",
        encoding="utf-8",
    )

    files = RtdsInputFiles(
        attendance=attendance_file,
        prescription=prescription_file,
    )

    with pytest.raises(
        RuntimeError,
        match="CSV2 Prescription contains no data rows",
    ):
        load_rtds_data(files)


def test_load_rtds_data_allows_blank_prescription_exposure_date(tmp_path):
    attendance_file = tmp_path / "attendance.csv"
    prescription_file = tmp_path / "prescription.csv"

    attendance_file.write_text(
        "RADIOTHERAPY_ATTENDANCE_DATE_AND_TIME,NHS_NUMBER\n"
        "2026-11-02 08:05:02,1234567890\n",
        encoding="utf-8",
    )

    prescription_file.write_text(
        "TIME_AND_DATE_OF_EXPOSURE,NHS_NUMBER\n,1234567890\n",
        encoding="utf-8",
    )

    files = RtdsInputFiles(
        attendance=attendance_file,
        prescription=prescription_file,
    )

    result = load_rtds_data(files)

    assert pd.isna(result.prescription["TIME_AND_DATE_OF_EXPOSURE"].iloc[0])


def test_load_rtds_data_rejects_invalid_prescription_exposure_date(tmp_path):
    attendance_file = tmp_path / "attendance.csv"
    prescription_file = tmp_path / "prescription.csv"

    attendance_file.write_text(
        "RADIOTHERAPY_ATTENDANCE_DATE_AND_TIME,NHS_NUMBER\n"
        "2026-11-02 08:05:02,1234567890\n",
        encoding="utf-8",
    )

    prescription_file.write_text(
        "TIME_AND_DATE_OF_EXPOSURE,NHS_NUMBER\nnot-a-date,1234567890\n",
        encoding="utf-8",
    )

    files = RtdsInputFiles(
        attendance=attendance_file,
        prescription=prescription_file,
    )

    with pytest.raises(
        RuntimeError,
        match=(
            "CSV2 Prescription contains 1 invalid value"
            r"\(s\) in 'TIME_AND_DATE_OF_EXPOSURE'"
        ),
    ):
        load_rtds_data(files)


def test_date_coverage_reports_rows_min_max_and_weekday(tmp_path):
    attendance_file = tmp_path / "attendance.csv"
    prescription_file = tmp_path / "prescription.csv"

    attendance_file.write_text(
        "RADIOTHERAPY_ATTENDANCE_DATE_AND_TIME,NHS_NUMBER\n"
        "2026-11-02 08:05:02,1234567890\n"
        "2026-11-30 08:44:30,1234567891\n",
        encoding="utf-8",
    )

    prescription_file.write_text(
        "TIME_AND_DATE_OF_EXPOSURE,NHS_NUMBER\n"
        "2026-10-01 07:43:59,1234567890\n"
        "2026-11-30 09:48:58,1234567891\n",
        encoding="utf-8",
    )

    data = load_rtds_data(
        RtdsInputFiles(
            attendance=attendance_file,
            prescription=prescription_file,
        )
    )

    attendance = get_attendance_coverage(data)
    prescription = get_prescription_coverage(data)

    assert attendance.row_count == 2
    assert format_coverage_date(attendance.earliest) == (
        "Monday 2 November 2026 08:05:02"
    )
    assert format_coverage_date(attendance.latest) == (
        "Monday 30 November 2026 08:44:30"
    )

    assert prescription.row_count == 2
    assert format_coverage_date(prescription.earliest) == (
        "Thursday 1 October 2026 07:43:59"
    )
    assert format_coverage_date(prescription.latest) == (
        "Monday 30 November 2026 09:48:58"
    )
