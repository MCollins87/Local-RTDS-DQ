"""Tests for application configuration."""

from pathlib import Path

import pytest

from rtds_dq.config import get_input_dir, get_output_dir


def test_get_input_dir_returns_configured_path(monkeypatch):
    monkeypatch.setenv("RTDS_DQ_INPUT_DIR", r"C:\RTDS-DQ-Test\input")

    result = get_input_dir()

    assert result == Path(r"C:\RTDS-DQ-Test\input")


def test_get_input_dir_raises_when_not_configured(monkeypatch):
    monkeypatch.delenv("RTDS_DQ_INPUT_DIR", raising=False)

    with pytest.raises(
        RuntimeError,
        match="RTDS_DQ_INPUT_DIR environment variable is not configured",
    ):
        get_input_dir()


def test_get_output_dir_returns_configured_path(monkeypatch):
    monkeypatch.setenv("RTDS_DQ_OUTPUT_DIR", r"C:\RTDS-DQ-Test\output")

    result = get_output_dir()

    assert result == Path(r"C:\RTDS-DQ-Test\output")


def test_get_output_dir_raises_when_not_configured(monkeypatch):
    monkeypatch.delenv("RTDS_DQ_OUTPUT_DIR", raising=False)

    with pytest.raises(
        RuntimeError,
        match="RTDS_DQ_OUTPUT_DIR environment variable is not configured",
    ):
        get_output_dir()
