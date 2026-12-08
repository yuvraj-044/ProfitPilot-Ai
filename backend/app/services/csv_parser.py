"""Centralized safe CSV reading utilities.

Preserves literal 'None' category values (e.g., marketing_campaign='None')
while treating actual empty/whitespace cells as missing values.
"""

import csv
import io
from pathlib import Path

import pandas as pd


class CSVParseError(ValueError):
    """Raised when a file cannot be parsed safely as a valid CSV."""


def _decode_raw_csv_bytes(raw: bytes) -> str:
    """Validate raw file bytes are non-empty, text-based, and decodable."""
    if not raw or len(raw.strip()) == 0:
        raise CSVParseError("CSV file is empty.")
    if b"\x00" in raw:
        raise CSVParseError(
            "Binary or null-byte content detected; file is not a valid CSV."
        )

    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise CSVParseError("CSV file encoding is unsupported or corrupted.")


def validate_csv_structure_text(text: str) -> None:
    """Verify decoded CSV text parses into consistent RFC-4180 CSV rows."""
    try:
        reader = csv.reader(io.StringIO(text))
        rows = [row for row in reader if len(row) > 0]
    except csv.Error as exc:
        raise CSVParseError(f"Malformed CSV syntax: {exc}") from exc

    if not rows or len(rows[0]) == 0:
        raise CSVParseError("CSV header row is missing or empty.")

    header_len = len(rows[0])
    for idx, row in enumerate(rows[1:], start=2):
        if len(row) != header_len:
            raise CSVParseError(
                f"Malformed CSV row {idx}: expected {header_len} columns, found {len(row)}."
            )


def validate_csv_structure_bytes(raw: bytes) -> None:
    """Verify raw bytes decode cleanly and parse as well-formed CSV rows."""
    text = _decode_raw_csv_bytes(raw)
    validate_csv_structure_text(text)


def read_csv_safely(csv_path: Path) -> pd.DataFrame:
    """Read a CSV file safely into a string-typed DataFrame preserving literal 'None'.

    Uses keep_default_na=False so literal 'None', 'NA', etc. are not silently
    coerced into NaN; genuinely empty cells remain '' for explicit missing checks.
    """
    if not csv_path.is_file():
        raise FileNotFoundError(f"Dataset CSV '{csv_path.name}' was not found.")

    raw = csv_path.read_bytes()
    text = _decode_raw_csv_bytes(raw)
    validate_csv_structure_text(text)

    try:
        return pd.read_csv(
            io.StringIO(text),
            dtype=str,
            keep_default_na=False,
        )
    except (pd.errors.EmptyDataError, pd.errors.ParserError, csv.Error) as exc:
        raise CSVParseError(f"Malformed CSV file: {exc}") from exc


def is_cell_missing(value: object) -> bool:
    """Return True only when a raw string cell is empty or whitespace."""
    if value is None:
        return True
    if isinstance(value, float) and pd.isna(value):
        return True
    return str(value).strip() == ""
