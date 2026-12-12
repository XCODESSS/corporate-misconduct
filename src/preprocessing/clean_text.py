"""
Clean raw MD&A text while preserving firm-year metadata.

Responsibilities
----------------
- Read labeled_firm_years.parquet.
- Clean only the mda field.
- Skip records with empty MD&A text.
- Preserve all metadata columns including fraudulent label.
- Write cleaned dataset to Parquet.

This module DOES NOT

- normalize text
- deduplicate records
- engineer features
- modify fraud labels
"""

from __future__ import annotations

import html
import re
import unicodedata
from typing import Any

import configs.settings as settings
import pyarrow as pa
import pyarrow.parquet as pq
from src.utils.logger import get_logger

logger = get_logger(__name__)

HTML_TAG_RE = re.compile(r"<[^>]+>")
WHITESPACE_RE = re.compile(r"\s+")
TABLE_BLOCK_RE = re.compile(r"##TABLE_START.*?(?:##TABLE_END|\Z)", re.DOTALL)
LEFTOVER_MARKER_RE = re.compile(r"##PAGE[ \t]*\d*|##TABLE_(?:START|END)")


def split_tables(text: str) -> tuple[str, int, float]:
    """
    Move marked tables out of the prose.

    Returns the prose, the number of tables and the share of
    non-whitespace characters that belonged to tables. A table
    without an end marker runs to the end of the text.
    """

    tables = TABLE_BLOCK_RE.findall(text)
    prose = TABLE_BLOCK_RE.sub("\n\n", text)
    prose = LEFTOVER_MARKER_RE.sub(" ", prose)
    table_chars = sum(len("".join(table.split())) for table in tables)
    prose_chars = len("".join(prose.split()))
    total = table_chars + prose_chars
    share = table_chars / total if total else 0.0
    return prose, len(tables), share


class MdaTextCleaner:
    """
    Clean MD&A text in the labeled firm-year dataset.
    """

    INPUT_FILE = settings.INTERIM_DIR / "labeled_firm_years.parquet"

    OUTPUT_FILE = settings.INTERIM_CLEANED_DIR / "cleaned_firm_years.parquet"

    def __init__(
        self,
        batch_size: int = 10_000,
    ) -> None:
        self.batch_size = batch_size
        self.rows_read = 0
        self.rows_written = 0
        self.rows_skipped = 0

    # ============================================================
    # Text Cleaning
    # ============================================================

    @staticmethod
    def clean_mda_parts(value: Any) -> tuple[str, int, float]:
        """
        Clean one MD&A value and separate its tables.

        Operations: decode HTML entities, remove HTML/XML tags,
        move marked tables out of the prose, normalize Unicode
        (NFKC), remove control characters, collapse spaces/tabs
        and excessive blank lines.

        Returns (prose, table_count, table_char_share).
        """

        if value is None:
            return "", 0, 0.0

        text = str(value)

        if not text.strip():
            return "", 0, 0.0

        text = html.unescape(text)
        text = HTML_TAG_RE.sub(" ", text)
        text, table_count, table_share = split_tables(text)
        text = unicodedata.normalize("NFKC", text)
        text = MdaTextCleaner._remove_control_characters(text)
        text = re.sub(r"\r\n?", "\n", text)
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)

        return text.strip(), table_count, table_share

    @staticmethod
    def clean_mda_text(value: Any) -> str:
        """
        Clean a single MD&A value and return only the prose.
        """

        return MdaTextCleaner.clean_mda_parts(value)[0]

    @staticmethod
    def _remove_control_characters(text: str) -> str:
        """
        Remove Unicode control characters while
        preserving newlines and tabs.
        """

        cleaned = []

        for ch in text:
            if ch in ("\n", "\t"):
                cleaned.append(ch)
                continue

            if unicodedata.category(ch).startswith("C"):
                continue

            cleaned.append(ch)

        return "".join(cleaned)

    # ============================================================
    # Record Processing
    # ============================================================

    def process_record(
        self,
        record: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Clean a single record.

        Every record is preserved.
        Empty MD&A documents are handled later in
        quality_checks.py.
        """

        cleaned_record = dict(record)

        prose, table_count, table_share = self.clean_mda_parts(record.get("mda"))

        cleaned_record["mda"] = prose
        cleaned_record["mda_table_count"] = table_count
        cleaned_record["mda_table_char_share"] = table_share

        return cleaned_record

    # ============================================================
    # Batch Writing
    # ============================================================

    def write_batch(
        self,
        batch: list[dict[str, Any]],
        writer: pq.ParquetWriter | None,
    ) -> pq.ParquetWriter:
        """
        Write one batch to Parquet.
        """

        import pandas as pd

        frame = pd.DataFrame.from_records(batch)

        object_cols = frame.select_dtypes(include=["object", "str"]).columns

        if len(object_cols) > 0:
            frame[object_cols] = frame[object_cols].astype("string")

        if writer is not None:
            table = pa.Table.from_pandas(
                frame,
                schema=writer.schema,
                preserve_index=False,
            )
        else:
            table = pa.Table.from_pandas(
                frame,
                preserve_index=False,
            )
            writer = pq.ParquetWriter(
                self.OUTPUT_FILE,
                table.schema,
                compression="snappy",
            )

        writer.write_table(table)

        return writer

    # ============================================================
    # Pipeline
    # ============================================================

    def run(self) -> None:
        """
        Stream labeled_firm_years.parquet,
        clean MD&A text, write cleaned output.
        """

        logger.info("=" * 70)
        logger.info("Starting MD&A text cleaning...")

        self.OUTPUT_FILE.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        parquet = pq.ParquetFile(self.INPUT_FILE)
        writer: pq.ParquetWriter | None = None
        batch: list[dict[str, Any]] = []

        try:
            for arrow_batch in parquet.iter_batches(batch_size=self.batch_size):
                records = pa.Table.from_batches([arrow_batch]).to_pylist()

                for record in records:
                    self.rows_read += 1

                    cleaned = self.process_record(record)

                    if cleaned is None:
                        continue

                    batch.append(cleaned)

                    if len(batch) >= self.batch_size:
                        writer = self.write_batch(batch, writer)
                        self.rows_written += len(batch)
                        batch.clear()

            if batch:
                writer = self.write_batch(batch, writer)
                self.rows_written += len(batch)
                batch.clear()

        finally:
            if writer is not None:
                writer.close()

        logger.info(
            "Cleaning complete | read=%d | written=%d | skipped=%d",
            self.rows_read,
            self.rows_written,
            self.rows_skipped,
        )

        logger.info(
            "Output: %s",
            self.OUTPUT_FILE,
        )

        logger.info("=" * 70)


# ============================================================
# Public API
# ============================================================


def clean_firm_year_mda_text() -> None:
    MdaTextCleaner().run()


def main() -> None:
    clean_firm_year_mda_text()


if __name__ == "__main__":
    main()
