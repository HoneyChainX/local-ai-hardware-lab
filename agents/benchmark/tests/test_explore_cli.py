import json
import os
from uuid import uuid4

import pytest
from lahl_benchmark.cli import main
from lahl_benchmark.reporting import sanitized_bytes
from lahl_benchmark_schema import LocalReport, RunSettings

pytestmark = pytest.mark.skipif(os.name != "posix", reason="secure report I/O is POSIX-only")


def test_explore_explicit_reports(tmp_path, capsys):
    report = LocalReport(
        run_id=uuid4(),
        outcome="not_run",
        reason="adapter_not_implemented",
        requested_settings=RunSettings(),
    )
    path = tmp_path / "private-report.json"
    path.write_bytes(sanitized_bytes(report))
    assert main(["explore", str(path)]) == 2
    assert str(path) not in capsys.readouterr().err
    assert main(["explore", "--consent", str(path), str(path)]) == 0
    output = capsys.readouterr().out
    data = json.loads(output)
    assert data["scope"] == "local_unverified"
    assert data["counts"][0]["report_count"] == 1
    assert data["counts"][0]["public_comparison_eligible"] is False
    assert str(report.run_id) not in output
    assert str(path) not in output


def test_explore_rejects_malformed_report_without_partial_output(tmp_path, capsys):
    path = tmp_path / "private-invalid.json"
    path.write_text('{"private": "canary"}', encoding="utf-8")
    assert main(["explore", "--consent", str(path)]) == 2
    result = capsys.readouterr()
    assert result.out == ""
    assert "canary" not in result.err
