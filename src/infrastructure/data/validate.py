"""Валидация исторических свечей: выравнивание по сетке ТФ и непрерывность.

Реализует требование «корректная подгрузка без пропусков, исторически правильно,
сразу валидировать что сдвиги корректны». См. docs/smc-spec.md §0 (антилукахед).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import polars as pl


class DataValidationError(Exception):
    """Фатальная ошибка целостности данных (например, свечи не выровнены по сетке ТФ)."""


@dataclass(slots=True)
class Gap:
    """Пропуск в ряду: между prev_ts и next_ts отсутствует `missing` свечей."""

    prev_ts: int
    next_ts: int
    missing: int


@dataclass(slots=True)
class ValidationReport:
    n: int
    first_ts: int | None
    last_ts: int | None
    gaps: list[Gap] = field(default_factory=list)
    duplicates: int = 0

    @property
    def missing_total(self) -> int:
        return sum(g.missing for g in self.gaps)

    @property
    def is_clean(self) -> bool:
        return not self.gaps and self.duplicates == 0


def validate_candles(df: pl.DataFrame, tf_ms: int) -> ValidationReport:
    """Проверить выровненность и непрерывность ряда (df отсортирован по ts, уникален).

    - Выравнивание по сетке ТФ нарушено -> DataValidationError (это баг, не предупреждение).
    - Пропуски (downtime биржи) -> в отчёт как Gap, без падения.
    """
    n = df.height
    if n == 0:
        return ValidationReport(n=0, first_ts=None, last_ts=None)

    # 1. Выравнивание: openTime каждой свечи кратен длительности ТФ (UTC-сетка).
    misaligned = df.filter((pl.col("ts") % tf_ms) != 0)
    if misaligned.height:
        bad = misaligned["ts"].head(3).to_list()
        raise DataValidationError(
            f"{misaligned.height} свечей не выровнены по сетке {tf_ms}ms (примеры ts={bad})"
        )

    # 2. Непрерывность: шаг между соседними openTime должен быть ровно tf_ms.
    d = df.select(diff=pl.col("ts").diff()).drop_nulls()
    duplicates = int(d.filter(pl.col("diff") == 0).height)
    gap_rows = (
        df.with_columns(diff=pl.col("ts").diff())
        .filter(pl.col("diff") > tf_ms)
        .with_columns(
            prev_ts=pl.col("ts") - pl.col("diff"),
            missing=(pl.col("diff") // tf_ms) - 1,
        )
        .select("prev_ts", "ts", "missing")
    )
    gaps = [
        Gap(prev_ts=int(r["prev_ts"]), next_ts=int(r["ts"]), missing=int(r["missing"]))
        for r in gap_rows.iter_rows(named=True)
    ]

    return ValidationReport(
        n=n,
        first_ts=int(df["ts"][0]),
        last_ts=int(df["ts"][-1]),
        gaps=gaps,
        duplicates=duplicates,
    )
