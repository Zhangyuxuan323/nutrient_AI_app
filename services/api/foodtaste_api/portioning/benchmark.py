from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal

METRIC_PRECISION = Decimal("0.000001")


@dataclass(frozen=True)
class ObservationMetrics:
    absolute_error_g: Decimal
    absolute_percent_error: Decimal


@dataclass(frozen=True)
class BenchmarkReport:
    sample_count: int
    mean_absolute_error_g: Decimal | None
    mean_absolute_percent_error: Decimal | None


def evaluate_observation(estimated_mass_g: Decimal, actual_mass_g: Decimal) -> ObservationMetrics:
    if actual_mass_g <= 0 or estimated_mass_g <= 0:
        raise ValueError("Benchmark masses must be positive")
    absolute_error = abs(estimated_mass_g - actual_mass_g)
    return ObservationMetrics(
        absolute_error_g=absolute_error.quantize(METRIC_PRECISION),
        absolute_percent_error=(absolute_error / actual_mass_g * 100).quantize(METRIC_PRECISION),
    )


def summarize_observations(
    observations: Iterable[tuple[Decimal, Decimal]],
) -> BenchmarkReport:
    metrics = [evaluate_observation(estimated, actual) for estimated, actual in observations]
    if not metrics:
        return BenchmarkReport(0, None, None)
    sample_count = len(metrics)
    return BenchmarkReport(
        sample_count=sample_count,
        mean_absolute_error_g=(
            sum((item.absolute_error_g for item in metrics), Decimal(0)) / sample_count
        ).quantize(METRIC_PRECISION),
        mean_absolute_percent_error=(
            sum((item.absolute_percent_error for item in metrics), Decimal(0)) / sample_count
        ).quantize(METRIC_PRECISION),
    )