from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import TypedDict

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "mionelo_metrics.json"
PNO_TARGET = 0.22


class TotalsPayload(TypedDict):
    visits: int
    cost: int
    conversions: int
    conversion_value: int
    pno_pct: float
    roas: float


class MonthlyPayload(TypedDict):
    month: str
    visits: int
    cost: int
    conversions: int
    conversion_value: int
    pno_pct: float


AnalystPayload = TypedDict(
    "AnalystPayload",
    {
        "period_months": int,
        "from": str,
        "to": str,
        "totals": TotalsPayload,
        "monthly": list[MonthlyPayload],
    },
)


@dataclass(frozen=True)
class MonthMetrics:
    month: str
    visits: int
    cost: int
    conversions: int
    conversion_value: int

    @property
    def pno(self) -> float:
        return self.cost / self.conversion_value

    @property
    def roas(self) -> float:
        return self.conversion_value / self.cost

    @property
    def conversion_rate(self) -> float:
        return self.conversions / self.visits

    @property
    def average_order_value(self) -> float:
        return self.conversion_value / self.conversions


@dataclass(frozen=True)
class KpiCard:
    key: str
    current: float
    previous: float
    delta_pct: float
    lower_is_better: bool

    @property
    def improved(self) -> bool:
        if self.delta_pct == 0:
            return False
        rising = self.delta_pct > 0
        return rising is not self.lower_is_better


def load_metrics(path: Path = DATA_PATH) -> list[MonthMetrics]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return [MonthMetrics(**row) for row in raw]


def select_period(metrics: list[MonthMetrics], months: int) -> list[MonthMetrics]:
    if months <= 0:
        return list(metrics)
    return metrics[-months:]


def _delta_pct(current: float, previous: float) -> float:
    if previous == 0:
        return 0.0
    return (current - previous) / previous * 100


def build_kpis(period: list[MonthMetrics]) -> list[KpiCard]:
    if len(period) < 2:
        raise ValueError("period must contain at least two months")
    current = period[-1]
    previous = period[-2]
    specs: list[tuple[str, float, float, bool]] = [
        ("visits", current.visits, previous.visits, False),
        ("cost", current.cost, previous.cost, True),
        ("conversions", current.conversions, previous.conversions, False),
        ("conversion_value", current.conversion_value, previous.conversion_value, False),
        ("pno", current.pno * 100, previous.pno * 100, True),
    ]
    return [
        KpiCard(
            key=key,
            current=cur,
            previous=prev,
            delta_pct=_delta_pct(cur, prev),
            lower_is_better=lower,
        )
        for key, cur, prev, lower in specs
    ]


def period_totals(period: list[MonthMetrics]) -> dict[str, float]:
    cost = sum(m.cost for m in period)
    value = sum(m.conversion_value for m in period)
    conversions = sum(m.conversions for m in period)
    visits = sum(m.visits for m in period)
    return {
        "visits": visits,
        "cost": cost,
        "conversions": conversions,
        "conversion_value": value,
        "pno": (cost / value * 100) if value else 0.0,
        "roas": (value / cost) if cost else 0.0,
    }


def chart_series(period: list[MonthMetrics]) -> dict[str, list[float | str]]:
    return {
        "labels": [m.month for m in period],
        "visits": [m.visits for m in period],
        "cost": [m.cost for m in period],
        "conversion_value": [m.conversion_value for m in period],
        "pno": [round(m.pno * 100, 2) for m in period],
        "target_pno": [round(PNO_TARGET * 100, 2) for _ in period],
    }


def analyst_payload(period: list[MonthMetrics]) -> AnalystPayload:
    totals = period_totals(period)
    return {
        "period_months": len(period),
        "from": period[0].month,
        "to": period[-1].month,
        "totals": {
            "visits": int(totals["visits"]),
            "cost": int(totals["cost"]),
            "conversions": int(totals["conversions"]),
            "conversion_value": int(totals["conversion_value"]),
            "pno_pct": round(totals["pno"], 2),
            "roas": round(totals["roas"], 2),
        },
        "monthly": [
            {
                "month": m.month,
                "visits": m.visits,
                "cost": m.cost,
                "conversions": m.conversions,
                "conversion_value": m.conversion_value,
                "pno_pct": round(m.pno * 100, 2),
            }
            for m in period
        ],
    }
