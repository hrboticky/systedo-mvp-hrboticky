from __future__ import annotations

import pytest

from app.services import metrics


def test_dataset_has_twelve_consistent_months() -> None:
    data = metrics.load_metrics()
    assert len(data) == 12
    for row in data:
        assert row.visits > 0
        assert row.conversions > 0
        assert row.conversion_value > 0
        assert row.cost > 0
        assert 0.10 < row.pno < 0.40
        assert abs(row.pno - row.cost / row.conversion_value) < 1e-9
        assert row.conversions < row.visits


def test_select_period_returns_last_n() -> None:
    data = metrics.load_metrics()
    assert len(metrics.select_period(data, 3)) == 3
    assert len(metrics.select_period(data, 6)) == 6
    assert metrics.select_period(data, 3) == data[-3:]
    assert metrics.select_period(data, 0) == data


def test_build_kpis_directions_and_delta() -> None:
    data = metrics.load_metrics()
    period = metrics.select_period(data, 3)
    kpis = {card.key: card for card in metrics.build_kpis(period)}
    assert set(kpis) == {"visits", "cost", "conversions", "conversion_value", "pno"}
    assert kpis["pno"].lower_is_better is True
    assert kpis["visits"].lower_is_better is False
    current = period[-1]
    previous = period[-2]
    expected = (current.visits - previous.visits) / previous.visits * 100
    assert kpis["visits"].delta_pct == pytest.approx(expected)


def test_build_kpis_requires_two_months() -> None:
    data = metrics.load_metrics()
    with pytest.raises(ValueError):
        metrics.build_kpis(data[:1])


def test_period_totals_match_pno_definition() -> None:
    period = metrics.select_period(metrics.load_metrics(), 6)
    totals = metrics.period_totals(period)
    assert totals["pno"] == pytest.approx(totals["cost"] / totals["conversion_value"] * 100)


def test_chart_series_lengths_align() -> None:
    period = metrics.select_period(metrics.load_metrics(), 12)
    series = metrics.chart_series(period)
    assert len(series["labels"]) == 12
    assert len(series["pno"]) == len(series["target_pno"]) == 12
