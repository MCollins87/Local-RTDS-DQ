"""Discovery and loading functions for ARIA RTDS CSV extracts."""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

CSV1_SIGNATURE_COLUMNS = {
    "RADIOTHERAPY_ATTENDANCE_IDENTIFIER",
    "RADIOTHERAPY_ATTENDANCE_DATE_AND_TIME",
    "LOCAL_VERSION_NUMBER_ATTENDANCE",
}

CSV2_SIGNATURE_COLUMNS = {
    "RADIOTHERAPY_PRESCRIPTION_IDENTIFIER",
    "RADIOTHERAPY_PLAN_IDENTIFIER",
    "TIME_AND_DATE_OF_EXPOSURE",
}

CSV1_ATTENDANCE_DATE_COLUMN = "RADIOTHERAPY_ATTENDANCE_DATE_AND_TIME"
CSV2_EXPOSURE_DATE_COLUMN = "TIME_AND_DATE_OF_EXPOSURE"

RTDS_DATETIME_FORMAT = "%Y-%m-%d %H:%M:%S"


@dataclass(frozen=True)
class RtdsInputFiles:
    """Paths to the identified RTDS input files."""

    attendance: Path
    prescription: Path


@dataclass(frozen=True)
class RtdsData:
    """Loaded RTDS datasets."""

    attendance: pd.DataFrame
    prescription: pd.DataFrame


@dataclass(frozen=True)
class DateCoverage:
    """Summary of the date coverage of an RTDS dataset."""

    row_count: int
    earliest: pd.Timestamp
    latest: pd.Timestamp


def read_csv_columns(file_path: Path) -> set[str]:
    """Read and return the column names from a CSV file."""
    try:
        columns = pd.read_csv(file_path, nrows=0).columns
    except (OSError, UnicodeError, pd.errors.ParserError) as error:
        raise RuntimeError(
            f"Unable to read CSV header from '{file_path.name}'."
        ) from error

    return {str(column).strip() for column in columns}


def classify_rtds_file(columns: set[str]) -> str | None:
    """Classify an RTDS file from its distinctive schema columns."""
    is_csv1 = CSV1_SIGNATURE_COLUMNS.issubset(columns)
    is_csv2 = CSV2_SIGNATURE_COLUMNS.issubset(columns)

    if is_csv1 and is_csv2:
        raise RuntimeError(
            "CSV schema is ambiguous because it contains both "
            "CSV1 and CSV2 signature columns."
        )

    if is_csv1:
        return "csv1"

    if is_csv2:
        return "csv2"

    return None


def discover_rtds_files(input_dir: Path) -> RtdsInputFiles:
    """Discover exactly one CSV1 and one CSV2 file in the input directory."""
    if not input_dir.exists():
        raise RuntimeError(f"Configured input directory does not exist: '{input_dir}'.")

    if not input_dir.is_dir():
        raise RuntimeError(
            f"Configured input location is not a directory: '{input_dir}'."
        )

    csv_files = sorted(input_dir.glob("*.csv"))

    if not csv_files:
        raise RuntimeError(
            f"No CSV files were found in the input directory: '{input_dir}'."
        )

    attendance_files: list[Path] = []
    prescription_files: list[Path] = []

    for file_path in csv_files:
        columns = read_csv_columns(file_path)
        file_type = classify_rtds_file(columns)

        if file_type == "csv1":
            attendance_files.append(file_path)
        elif file_type == "csv2":
            prescription_files.append(file_path)

    if len(attendance_files) != 1:
        raise RuntimeError(
            "Expected exactly one CSV1 Attendance file, "
            f"but found {len(attendance_files)}."
        )

    if len(prescription_files) != 1:
        raise RuntimeError(
            "Expected exactly one CSV2 Prescription file, "
            f"but found {len(prescription_files)}."
        )

    return RtdsInputFiles(
        attendance=attendance_files[0],
        prescription=prescription_files[0],
    )


def parse_datetime_column(
    dataframe: pd.DataFrame,
    column: str,
    dataset_name: str,
) -> pd.Series:
    """Parse an RTDS datetime column and reject populated invalid values."""
    raw_values = dataframe[column]

    populated = raw_values.notna() & raw_values.str.strip().ne("")

    parsed_values = pd.to_datetime(
        raw_values,
        format=RTDS_DATETIME_FORMAT,
        errors="coerce",
    )

    invalid = populated & parsed_values.isna()

    if invalid.any():
        raise RuntimeError(
            f"{dataset_name} contains {int(invalid.sum())} invalid "
            f"value(s) in '{column}'."
        )

    return parsed_values


def load_rtds_data(files: RtdsInputFiles) -> RtdsData:
    """Load identified RTDS CSV files and parse activity dates."""
    try:
        attendance = pd.read_csv(files.attendance, dtype=str)
        prescription = pd.read_csv(files.prescription, dtype=str)
    except (OSError, UnicodeError, pd.errors.ParserError) as error:
        raise RuntimeError("Unable to load RTDS CSV data.") from error

    if attendance.empty:
        raise RuntimeError("CSV1 Attendance contains no data rows.")

    if prescription.empty:
        raise RuntimeError("CSV2 Prescription contains no data rows.")

    attendance[CSV1_ATTENDANCE_DATE_COLUMN] = parse_datetime_column(
        attendance, CSV1_ATTENDANCE_DATE_COLUMN, "CSV1 Attendance"
    )

    prescription[CSV2_EXPOSURE_DATE_COLUMN] = parse_datetime_column(
        prescription, CSV2_EXPOSURE_DATE_COLUMN, "CSV2 Prescription"
    )

    return RtdsData(
        attendance=attendance,
        prescription=prescription,
    )


def get_date_coverage(
    dataframe: pd.DataFrame,
    column: str,
    dataset_name: str,
) -> DateCoverage:
    """Return row count and min/max activity dates for an RTDS dataset."""
    dates = dataframe[column].dropna()

    if dates.empty:
        raise RuntimeError(
            f"{dataset_name} contains no populated values in '{column}'."
        )

    return DateCoverage(
        row_count=len(dataframe),
        earliest=dates.min(),
        latest=dates.max(),
    )


def get_attendance_coverage(data: RtdsData) -> DateCoverage:
    """Return activity coverage for CSV1 Attendance."""
    return get_date_coverage(
        data.attendance,
        CSV1_ATTENDANCE_DATE_COLUMN,
        "CSV1 Attendance",
    )


def get_prescription_coverage(data: RtdsData) -> DateCoverage:
    """Return exposure coverage for CSV2 Prescription."""
    return get_date_coverage(
        data.prescription,
        CSV2_EXPOSURE_DATE_COLUMN,
        "CSV2 Prescription",
    )


def format_coverage_date(value: pd.Timestamp) -> str:
    """Format an RTDS activity date for operator-facing output."""
    return f"{value.strftime('%A')} {value.day} {value.strftime('%B %Y %H:%M:%S')}"
