"""Descriptive within-run summaries; no inference, percentiles, or accuracy claims."""

from collections import defaultdict
from dataclasses import dataclass
from statistics import median

from lahl_benchmark_schema import LocalReport, MetricId


@dataclass(frozen=True)
class Summary:
    metric: MetricId
    method: str
    scope: str
    phase: str
    unit: str
    requested_trials: int
    attempted_trials: int
    valid_count: int
    minimum: int | float
    median: int | float
    maximum: int | float


def summaries(report: LocalReport) -> tuple[Summary, ...]:
    report = LocalReport.model_validate(report)
    groups = defaultdict(list)
    for trial in report.trials:
        if trial.outcome != "completed":
            continue
        # Never mix distinct effective configurations or accounting definitions.
        effective = (
            trial.runtime.model_dump_json()
            if trial.runtime is not None
            else trial.effective_settings.model_dump_json()
            if trial.effective_settings is not None
            else None
        )
        for observation in trial.observations:
            if observation.status == "valid":
                key = (
                    observation.metric,
                    observation.method,
                    observation.scope,
                    observation.phase,
                    observation.unit,
                    effective,
                )
                groups[key].append(observation.value)
    return tuple(
        Summary(
            *key[:5],
            report.requested_settings.trials,
            len(report.trials),
            len(values),
            min(values),
            median(values),
            max(values),
        )
        for key, values in groups.items()
    )
