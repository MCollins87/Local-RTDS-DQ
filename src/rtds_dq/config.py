"""Application configuration for the Local RTDS Data Quality Validator."""

import os
from pathlib import Path


def get_input_dir() -> Path:
    """Return the configured directory containing RTDS input files."""
    value = os.environ.get("RTDS_DQ_INPUT_DIR")

    if not value:
        raise RuntimeError(
            "RTDS_DQ_INPUT_DIR environment variable is not configured."
        )

    return Path(value)


def get_output_dir() -> Path:
    """Return the configured directory for generated DQ reports."""
    value = os.environ.get("RTDS_DQ_OUTPUT_DIR")

    if not value:
        raise RuntimeError(
            "RTDS_DQ_OUTPUT_DIR environment variable is not configured."
        )

    return Path(value)
