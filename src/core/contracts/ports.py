"""Порты (интерфейсы) hexagonal-архитектуры. Реализации — в infrastructure/.

Домен зависит только от этих абстракций, не от конкретных бирж/хранилищ.
polars импортируется только для типизации (TYPE_CHECKING), чтобы core оставался
лёгким на рантайме.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

from core.types.enums import Timeframe

if TYPE_CHECKING:
    import polars as pl

Interval = tuple[int, int]  # [start, end), миллисекунды


@runtime_checkable
class IKlineSource(Protocol):
    """Источник сырых свечей (например, Bybit REST)."""

    async def fetch(
        self, symbol: str, timeframe: Timeframe, start_ms: int, end_ms: int
    ) -> "pl.DataFrame":
        """Подгрузить свечи в окне [start_ms, end_ms): выровненные, сортированные, уникальные."""
        ...


@runtime_checkable
class ICandleStore(Protocol):
    """Хранилище свечей (parquet) с учётом покрытия диапазонов."""

    def load(
        self, symbol: str, timeframe: Timeframe, start_ms: int | None = None, end_ms: int | None = None
    ) -> "pl.DataFrame | None": ...

    def save(
        self, symbol: str, timeframe: Timeframe, df: "pl.DataFrame", requested: Interval
    ) -> None: ...

    def has_range(self, symbol: str, timeframe: Timeframe, start_ms: int, end_ms: int) -> bool: ...

    def missing_ranges(
        self, symbol: str, timeframe: Timeframe, start_ms: int, end_ms: int
    ) -> list[Interval]:
        """Какие куски [start_ms, end_ms) ещё не загружены."""
        ...
