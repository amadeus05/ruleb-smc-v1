"""Порты (интерфейсы) hexagonal-архитектуры. Реализации — в infrastructure/.

Домен зависит только от этих абстракций, не от конкретных бирж/хранилищ.
Это позволяет одному и тому же коду детекторов работать и в бэктесте, и в live —
меняется лишь адаптер за портом.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from core.types.enums import Timeframe
from core.types.market import CandleSeries


@runtime_checkable
class IDataSource(Protocol):
    """Источник сырых свечей (например, Bybit REST/WS)."""

    async def fetch_klines(
        self,
        symbol: str,
        timeframe: Timeframe,
        start_ms: int,
        end_ms: int,
    ) -> CandleSeries:
        """Подкачать свечи в окне [start_ms, end_ms). Гарантирует сортировку по ts."""
        ...


@runtime_checkable
class ICandleRepository(Protocol):
    """Хранилище свечей (parquet). Кэш между прогонами бэктеста."""

    def save(self, series: CandleSeries) -> None: ...

    def load(
        self,
        symbol: str,
        timeframe: Timeframe,
        start_ms: int,
        end_ms: int,
    ) -> CandleSeries | None:
        """Вернуть серию из кэша или None, если данных нет/неполные."""
        ...

    def has_range(
        self,
        symbol: str,
        timeframe: Timeframe,
        start_ms: int,
        end_ms: int,
    ) -> bool:
        """Покрыт ли запрошенный диапазон полностью."""
        ...
