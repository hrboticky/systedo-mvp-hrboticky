from __future__ import annotations

import json
from pathlib import Path

MONTHS = [
    "2025-06",
    "2025-07",
    "2025-08",
    "2025-09",
    "2025-10",
    "2025-11",
    "2025-12",
    "2026-01",
    "2026-02",
    "2026-03",
    "2026-04",
    "2026-05",
]

VISITS = [38200, 39600, 37100, 41800, 49500, 61200, 74800, 45300, 47900, 52600, 55100, 58700]
CONVERSION_RATE = [
    0.019,
    0.018,
    0.017,
    0.020,
    0.021,
    0.023,
    0.025,
    0.018,
    0.020,
    0.021,
    0.022,
    0.024,
]
AVERAGE_ORDER_VALUE = [498, 505, 489, 512, 548, 612, 638, 521, 516, 524, 533, 547]
TARGET_PNO = [0.205, 0.221, 0.292, 0.268, 0.231, 0.198, 0.176, 0.236, 0.214, 0.201, 0.189, 0.182]


def build_rows() -> list[dict[str, str | int]]:
    rows: list[dict[str, str | int]] = []
    for month, visits, cr, aov, pno in zip(
        MONTHS, VISITS, CONVERSION_RATE, AVERAGE_ORDER_VALUE, TARGET_PNO, strict=True
    ):
        conversions = round(visits * cr)
        conversion_value = conversions * aov
        cost = round(conversion_value * pno)
        rows.append(
            {
                "month": month,
                "visits": visits,
                "cost": cost,
                "conversions": conversions,
                "conversion_value": conversion_value,
            }
        )
    return rows


def main() -> None:
    rows = build_rows()
    out = Path(__file__).resolve().parent.parent / "app" / "data" / "mionelo_metrics.json"
    out.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
