"""Halvern's 4-4-5 fiscal calendar.

Fiscal years have 52 weeks and start on a Sunday near 1 January. Each quarter
has months of 4, 4 and 5 weeks. Period IDs:

    FY27-W05  week      FY27-M02  month      FY27-Q1  quarter      FY27  year

All generator arrays are indexed by a global week index: 0 is FY25-W01.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

import pandas as pd

FY_START = {2025: date(2024, 12, 29), 2026: date(2025, 12, 28), 2027: date(2026, 12, 27)}
FISCAL_YEARS = sorted(FY_START)
WEEKS_PER_YEAR = 52
MONTH_WEEKS = [4, 4, 5] * 4  # 4-4-5 pattern

# "Today" for the mock company: Sunday 6 December 2026, start of FY26-W50.
TODAY = date(2026, 12, 6)


def fy_label(fy: int) -> str:
    return f"FY{fy % 100:02d}"


@dataclass(frozen=True)
class Week:
    index: int  # global week index, 0 = FY25-W01
    fiscal_year: int
    week: int  # 1..52
    month: int  # 1..12
    quarter: int  # 1..4
    start: date

    @property
    def id(self) -> str:
        return f"{fy_label(self.fiscal_year)}-W{self.week:02d}"

    @property
    def month_id(self) -> str:
        return f"{fy_label(self.fiscal_year)}-M{self.month:02d}"

    @property
    def quarter_id(self) -> str:
        return f"{fy_label(self.fiscal_year)}-Q{self.quarter}"

    @property
    def end(self) -> date:
        return self.start + timedelta(days=6)


def _build_weeks() -> list[Week]:
    weeks = []
    for fy in FISCAL_YEARS:
        w = 1
        for m, n in enumerate(MONTH_WEEKS, start=1):
            for _ in range(n):
                start = FY_START[fy] + timedelta(weeks=w - 1)
                weeks.append(Week(len(weeks), fy, w, m, (m - 1) // 3 + 1, start))
                w += 1
    return weeks


WEEKS: list[Week] = _build_weeks()
N_WEEKS = len(WEEKS)
WEEK_BY_ID = {w.id: w for w in WEEKS}


def week_index(d: date) -> int:
    """Global week index of the fiscal week containing date d."""
    return (d - FY_START[FISCAL_YEARS[0]]).days // 7


CURRENT_WEEK = week_index(TODAY)  # FY26-W50
HIST_END = CURRENT_WEEK - 1  # last complete week of history (FY26-W49)
CURRENT_CYCLE_MONTH = WEEKS[CURRENT_WEEK].month_id  # FY26-M12


def wid(i: int) -> str:
    return WEEKS[i].id


def weeks_in_month(month_id: str) -> list[int]:
    return [w.index for w in WEEKS if w.month_id == month_id]


def month_ids() -> list[str]:
    seen: list[str] = []
    for w in WEEKS:
        if w.month_id not in seen:
            seen.append(w.month_id)
    return seen


def fiscal_periods() -> tuple[pd.DataFrame, pd.DataFrame]:
    """FiscalPeriod nodes and PeriodRollsUp edges."""
    rows, edges = [], []
    for fy in FISCAL_YEARS:
        fw = [w for w in WEEKS if w.fiscal_year == fy]
        rows.append(dict(id=fy_label(fy), name=f"Fiscal {fy}", grain="year", start_date=fw[0].start,
                         end_date=fw[-1].end, fiscal_year=fy))
        for q in range(1, 5):
            qw = [w for w in fw if w.quarter == q]
            qid = qw[0].quarter_id
            rows.append(dict(id=qid, name=f"{fy_label(fy)} Q{q}", grain="quarter", start_date=qw[0].start,
                             end_date=qw[-1].end, fiscal_year=fy))
            edges.append(dict(source_id=qid, target_id=fy_label(fy)))
        for m in range(1, 13):
            mw = [w for w in fw if w.month == m]
            mid = mw[0].month_id
            rows.append(dict(id=mid, name=f"{fy_label(fy)} P{m:02d}", grain="month", start_date=mw[0].start,
                             end_date=mw[-1].end, fiscal_year=fy))
            edges.append(dict(source_id=mid, target_id=mw[0].quarter_id))
        for w in fw:
            rows.append(dict(id=w.id, name=f"{fy_label(fy)} week {w.week}", grain="week", start_date=w.start,
                             end_date=w.end, fiscal_year=fy))
            edges.append(dict(source_id=w.id, target_id=w.month_id))
    return pd.DataFrame(rows), pd.DataFrame(edges)
