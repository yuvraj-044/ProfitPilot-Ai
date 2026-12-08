"""Centralized safe CSV reading utilities.

Preserves literal 'None' category values (e.g., marketing_campaign='None')
while treating actual empty/whitespace cells as missing values.
"""

import csv
from pathlib import Path

import pandas as pd


class CSVParseError(ValueError):
    """Raised when a file cannot be parsed safely as a valid CSV."""


def _validate_raw_csv_bytes(raw: bytes) -> str:
    """Validate raw file bytes are non-empty, text-based, and decodable."""
    if not raw or len(raw.strip()) == 0:
        raise CSVParseError("CSV file is empty.")
    if b"\x00" in raw:
        raise CSVParseError("Binary or null-byte content detected; file is not a valid CSV.")

    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise CSVParseError("CSV file encoding is unsupported or corrupted.")


def validate_csv_structure_bytes(raw: bytes) -> None:
    """Verify raw bytes decode cleanly and parse as well-formed CSV rows."""
    text = _validate_raw_csv_bytes(raw)
    lines = [line for line in text.splitlines() if line.strip() != ""]
    if not lines:
        raise CSVParseError("CSV file contains no header or data rows.")

    try:
        reader = csv.reader(lines)
        rows = list(reader)
    except csv.Error as exc:
        raise CSVParseError(f"Malformed CSV syntax: {exc}") from exc

    if not rows or len(rows[0]) == 0:
        raise CSVParseError("CSV header row is missing or empty.")

    header_len = len(rows[0])
    # Require consistent field counts across parsed rows (csv.reader respects quotes/newlines)
    for idx, row in enumerate(rows[1:], start=2):
        if len(row) != header_len:
            raise CSVParseError(
                f"Malformed CSV row {idx}: expected {header_len} columns, found {len(row)}."
            )


def read_csv_safely(csv_path: Path) -> pd.DataFrame:
    """Read a CSV file safely into a string-typed DataFrame preserving literal 'None'.

    Uses keep_default_na=False so literal 'None', 'NA', etc. are not silently
    coerced into NaN; genuinely empty cells remain '' for explicit missing checks.
    """
    if not csv_path.is_file():
        raise FileNotFoundError(f"Dataset CSV not found at {csv_path}.")

    raw = csv_path.read_bytes()
    validate_csv_structure_bytes(raw)

    last_error: Exception | None = None
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            df = pd.read_csv(
                csv_path,
                dtype=str,
                keep_default_na=False,
                encoding=encoding,
            )
            return df
        except UnicodeDecodeError as exc:
            last_error = exc
            continue
        except (pd.errors.EmptyDataError, pd.errors.ParserError, csv.Error) as exc:
            raise CSVParseError(f"Malformed CSV file: {exc}") from exc

    raise CSVParseError(f"Unable to decode CSV file: {last_error}")


def is_cell_missing(value: object) -> bool:
    """Return True only when a raw string cell is empty or whitespace."""
    if value is None:
        return True
    if isinstance(value, float) and pd.isna(value):
        return True
    return str(value).strip() == ""
