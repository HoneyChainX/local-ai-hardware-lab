"""Private, ephemeral index of explicitly imported local reports; never a public dataset."""

import hashlib
import sqlite3

from .reporting import ReportError, parse_report, sanitized_bytes

MAX_REPORTS = 1000


class LocalReportIndex:
    """In-memory only. No file storage, network, ingestion endpoint or publication."""

    def __init__(self):
        self._db = sqlite3.connect(":memory:")
        self._db.execute(
            """
            CREATE TABLE local_reports (
                run_id TEXT PRIMARY KEY,
                digest TEXT NOT NULL,
                protocol TEXT NOT NULL,
                outcome TEXT NOT NULL,
                evidence TEXT NOT NULL,
                attempts INTEGER NOT NULL,
                verification TEXT NOT NULL CHECK (verification = 'unverified')
            )
            """
        )

    def close(self):
        self._db.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def add(self, body: bytes, *, consent: bool = False) -> bool:
        """Validate the report; return False for an identical re-import."""
        if consent is not True:
            raise ReportError("explicit_index_consent_required")
        report = parse_report(body)
        digest = hashlib.sha256(sanitized_bytes(report)).hexdigest()
        run_id = str(report.run_id)
        with self._db:
            existing = self._db.execute(
                "SELECT digest FROM local_reports WHERE run_id = ?", (run_id,)
            ).fetchone()
            if existing is not None:
                if existing[0] != digest:
                    raise ReportError("report_id_conflict")
                return False
            count = self._db.execute("SELECT count(*) FROM local_reports").fetchone()[0]
            if count >= MAX_REPORTS:
                raise ReportError("index_capacity_reached")
            self._db.execute(
                """
                INSERT INTO local_reports
                VALUES (?, ?, ?, ?, ?, ?, 'unverified')
                """,
                (
                    run_id,
                    digest,
                    report.protocol_id,
                    report.outcome,
                    report.evidence,
                    len(report.trials),
                ),
            )
        return True

    def counts(self) -> list[dict]:
        """Return only counts of local unverified reports; never performance rankings."""
        rows = self._db.execute(
            """
            SELECT protocol, outcome, evidence, count(*)
            FROM local_reports
            GROUP BY protocol, outcome, evidence
            ORDER BY protocol, outcome, evidence
            """
        ).fetchall()
        return [
            {
                "protocol": protocol,
                "outcome": outcome,
                "evidence": evidence,
                "report_count": count,
                "verification": "unverified",
                "public_comparison_eligible": False,
            }
            for protocol, outcome, evidence, count in rows
        ]
