"""Parquet-репозиторий свечей + meta покрытия.

Раскладка: {base}/{category}/{symbol}/{interval}.parquet  (+ .meta.json рядом).
meta хранит список уже запрошенных интервалов покрытия [start, end) — на нём держится
требование «грузить только если по монете и интервалу нет диапазона данных».
Хранение покрытия отдельно от данных решает проблему «начало раньше листинга»: пустой
префикс не будет перекачиваться каждый прогон.
"""

from __future__ import annotations

import json
from pathlib import Path

import polars as pl

from core.types.enums import Timeframe

from .bybit_source import OHLCV_SCHEMA
from .intervals import Interval, covers, merge_intervals, subtract


class ParquetCandleRepository:
    def __init__(self, base_dir: Path, category: str) -> None:
        self.base = Path(base_dir) / category

    # --- пути ---
    def _dir(self, symbol: str) -> Path:
        return self.base / symbol

    def _data_path(self, symbol: str, tf: Timeframe) -> Path:
        return self._dir(symbol) / f"{tf.value}.parquet"

    def _meta_path(self, symbol: str, tf: Timeframe) -> Path:
        return self._dir(symbol) / f"{tf.value}.meta.json"

    # --- покрытие ---
    def covered_intervals(self, symbol: str, tf: Timeframe) -> list[Interval]:
        p = self._meta_path(symbol, tf)
        if not p.exists():
            return []
        raw = json.loads(p.read_text(encoding="utf-8"))
        return merge_intervals([tuple(iv) for iv in raw.get("intervals", [])])

    def has_range(self, symbol: str, tf: Timeframe, start_ms: int, end_ms: int) -> bool:
        return covers(self.covered_intervals(symbol, tf), start_ms, end_ms)

    def missing_ranges(self, symbol: str, tf: Timeframe, start_ms: int, end_ms: int) -> list[Interval]:
        """Какие куски [start_ms, end_ms) ещё не загружены."""
        return subtract((start_ms, end_ms), self.covered_intervals(symbol, tf))

    # --- данные ---
    def load(self, symbol: str, tf: Timeframe, start_ms: int | None = None, end_ms: int | None = None) -> pl.DataFrame | None:
        p = self._data_path(symbol, tf)
        if not p.exists():
            return None
        df = pl.read_parquet(p)
        if start_ms is not None:
            df = df.filter(pl.col("ts") >= start_ms)
        if end_ms is not None:
            df = df.filter(pl.col("ts") < end_ms)
        return df.sort("ts")

    def save(self, symbol: str, tf: Timeframe, df: pl.DataFrame, requested: Interval) -> None:
        """Дописать свечи (merge+dedupe) и расширить meta покрытием `requested`."""
        self._dir(symbol).mkdir(parents=True, exist_ok=True)
        data_path = self._data_path(symbol, tf)

        if data_path.exists():
            existing = pl.read_parquet(data_path)
            df = pl.concat([existing, df.cast(OHLCV_SCHEMA)], how="vertical_relaxed")
        merged = df.unique(subset="ts", keep="first").sort("ts")
        merged.write_parquet(data_path)

        intervals = merge_intervals([*self.covered_intervals(symbol, tf), requested])
        self._meta_path(symbol, tf).write_text(
            json.dumps({"intervals": [list(iv) for iv in intervals]}, indent=2),
            encoding="utf-8",
        )
