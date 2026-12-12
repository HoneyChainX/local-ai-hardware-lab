from uuid import uuid4

import pytest
from lahl_benchmark.local_index import LocalReportIndex
from lahl_benchmark.reporting import ReportError, sanitized_bytes
from lahl_benchmark_schema import LocalReport, RunSettings


def _report():
    return LocalReport(
        run_id=uuid4(),
        outcome="not_run",
        reason="adapter_not_implemented",
        requested_settings=RunSettings(),
    )


def test_index_requires_consent_and_deduplicates():
    body = sanitized_bytes(_report())
    with LocalReportIndex() as index:
        with pytest.raises(ReportError, match="explicit_index_consent_required"):
            index.add(body)
        assert index.counts() == []
        assert index.add(body, consent=True) is True
        assert index.add(body, consent=True) is False
        assert index.counts() == [
            {
                "protocol": "llama_cpp_text_fresh_v1",
                "outcome": "not_run",
                "evidence": "none",
                "report_count": 1,
                "verification": "unverified",
                "public_comparison_eligible": False,
            }
        ]


def test_index_rejects_conflict_and_test_reports():
    report = _report()
    with LocalReportIndex() as index:
        index.add(sanitized_bytes(report), consent=True)
        changed = report.model_copy(update={"reason": "unsupported_platform"})
        with pytest.raises(ReportError, match="report_id_conflict"):
            index.add(sanitized_bytes(changed), consent=True)
        test_only = report.model_copy(update={"test_only": True})
        with pytest.raises(ReportError):
            index.add(test_only.model_dump_json().encode(), consent=True)
        assert index.counts()[0]["report_count"] == 1
