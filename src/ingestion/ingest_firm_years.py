"""
Ingest FinNLP firm-year datasets.

Responsibilities
----------------
- Stream firm_years.json and firm_years_labels.json in fixed-size
  batches, so memory use depends on the batch size, not the file size.
- Validate required columns and compare the two schemas.
- Write one combined Parquet dataset, firm years first, then labels.
- Generate an ingestion report.

This module DOES NOT

- clean text
- normalize text
- deduplicate records
- create fraud labels
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import configs.settings as settings
import ijson
import pyarrow as pa
import pyarrow.parquet as pq
from src.utils.logger import get_logger

logger = get_logger(__name__)

STRING_COLUMNS = [
    "name",
    "city",
    "state",
    "sic",
    "incorp_state",
    "filing_type",
    "fye",
    "filing_date",
    "reporting_date",
    "url",
    "mda",
]

OUTPUT_SCHEMA = pa.schema(
    [("cik", pa.int64())] + [(column, pa.string()) for column in STRING_COLUMNS]
)

DEFAULT_BATCH_SIZE = 2_000


class FirmYearsIngestion:
    """
    Ingest and combine the FinNLP firm-year datasets batch by batch.
    """

    FIRM_YEARS_FILE = settings.FINNLP_DIR / "firm_years.json"

    LABEL_FIRM_YEARS_FILE = settings.FINNLP_DIR / "firm_years_labels.json"

    OUTPUT_FILE = settings.INTERIM_DIR / "firm_years_combined.parquet"

    REPORT_FILE = settings.INTERIM_VALIDATED_DIR / "firm_years_ingestion_report.json"

    REQUIRED_COLUMNS = [
        "cik",
        "name",
        "filing_type",
        "filing_date",
        "reporting_date",
        "fye",
        "mda",
    ]

    def __init__(self, batch_size: int = DEFAULT_BATCH_SIZE) -> None:
        if batch_size < 1:
            raise ValueError("batch_size must be at least 1")

        self.batch_size = batch_size
        self.firm_year_rows = 0
        self.label_rows = 0
        self.total_rows = 0
        self.batches_written = 0
        self.schema_match = False
        self.dropped_unknown_columns: list[str] = []

    # ============================================================
    # Streaming
    # ============================================================

    def iter_batches(
        self,
        dataset_path: Path,
    ) -> Iterator[list[dict[str, Any]]]:
        """
        Yield lists of at most batch_size records from a JSON array.
        Only the current batch is held in memory.
        """

        batch: list[dict[str, Any]] = []

        with open(dataset_path, "rb") as file:
            for record in ijson.items(file, "item", use_float=True):
                batch.append(record)

                if len(batch) >= self.batch_size:
                    yield batch
                    batch = []

        if batch:
            yield batch

    def write_dataset(
        self,
        dataset_path: Path,
        writer: pq.ParquetWriter,
    ) -> tuple[int, set[str]]:
        """
        Stream one dataset into the open writer.

        Returns the number of rows written and every field name seen.
        Raises ValueError when a required column never appears.
        """

        logger.info("Streaming %s in batches of %d", dataset_path.name, self.batch_size)

        rows = 0
        columns_seen: set[str] = set()

        for batch in self.iter_batches(dataset_path):
            for record in batch:
                columns_seen.update(record)

            writer.write_table(pa.Table.from_pylist(batch, schema=OUTPUT_SCHEMA))

            rows += len(batch)
            self.batches_written += 1

            logger.info("%s: %d records written", dataset_path.name, rows)

        missing = [c for c in self.REQUIRED_COLUMNS if c not in columns_seen]

        if missing:
            raise ValueError(f"{dataset_path.name} is missing columns: {missing}")

        return rows, columns_seen

    # ============================================================
    # Schema comparison
    # ============================================================

    def compare_schemas(
        self,
        firm_year_columns: set[str],
        label_columns: set[str],
    ) -> None:
        """
        Record whether both files carry the same fields, and which
        fields are not in the output schema (they are not written).
        """

        self.schema_match = firm_year_columns == label_columns

        if not self.schema_match:
            logger.warning(
                "Schema difference. Only in firm_years: %s. Only in labels: %s.",
                sorted(firm_year_columns - label_columns),
                sorted(label_columns - firm_year_columns),
            )

        self.dropped_unknown_columns = sorted(
            (firm_year_columns | label_columns) - set(OUTPUT_SCHEMA.names)
        )

        if self.dropped_unknown_columns:
            logger.warning(
                "Fields not in the output schema were dropped: %s",
                self.dropped_unknown_columns,
            )

    # ============================================================
    # Reporting
    # ============================================================

    def report(self) -> dict[str, Any]:
        """
        Build the ingestion report.
        """

        return {
            "firm_year_records": self.firm_year_rows,
            "label_firm_year_records": self.label_rows,
            "combined_records": self.total_rows,
            "schema_match": self.schema_match,
            "dropped_unknown_columns": self.dropped_unknown_columns,
            "batch_size": self.batch_size,
            "batches_written": self.batches_written,
            "deduplication_performed": False,
            "deduplication_stage": "src/preprocessing/deduplicate.py",
        }

    def write_report(self) -> None:
        """
        Write the ingestion report.
        """

        with open(self.REPORT_FILE, "w", encoding="utf-8") as file:
            json.dump(self.report(), file, indent=4, ensure_ascii=False)

        logger.info("Ingestion report written to: %s", self.REPORT_FILE)

    def log_summary(self) -> None:
        """
        Log an ingestion summary.
        """

        logger.info("=" * 70)
        logger.info("Firm-Year Ingestion Summary")
        logger.info("=" * 70)

        for key, value in self.report().items():
            logger.info("%s: %s", key, value)

        logger.info("=" * 70)

    # ============================================================
    # Pipeline
    # ============================================================

    def run(self) -> None:
        """
        Execute the ingestion pipeline.

        Writes to a temporary file and renames it at the end, so a
        failed run never leaves a partial output behind.
        """

        logger.info("=" * 70)
        logger.info("Starting firm-year ingestion...")

        partial = self.OUTPUT_FILE.with_name(self.OUTPUT_FILE.name + ".partial")
        partial.unlink(missing_ok=True)

        try:
            with pq.ParquetWriter(
                partial, OUTPUT_SCHEMA, compression="snappy"
            ) as writer:
                self.firm_year_rows, firm_year_columns = self.write_dataset(
                    self.FIRM_YEARS_FILE, writer
                )
                self.label_rows, label_columns = self.write_dataset(
                    self.LABEL_FIRM_YEARS_FILE, writer
                )
        except BaseException:
            partial.unlink(missing_ok=True)
            raise

        partial.replace(self.OUTPUT_FILE)

        self.total_rows = self.firm_year_rows + self.label_rows
        self.compare_schemas(firm_year_columns, label_columns)

        self.write_report()
        self.log_summary()

        logger.info("Firm-year ingestion completed successfully.")
        logger.info("=" * 70)


# ============================================================
# Public API
# ============================================================


def ingest_firm_years() -> None:
    """
    Execute the firm-year ingestion pipeline.
    """

    FirmYearsIngestion().run()


def main() -> None:
    """
    CLI entry point.
    """

    ingest_firm_years()


if __name__ == "__main__":
    main()
