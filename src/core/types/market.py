"""Базовые рыночные типы: свеча и серия. См. docs/smc-spec.md §0."""

from __future__ import annotations

from dataclasses import dataclass

from .enums import Timeframe


@dataclass(frozen=True, slots=True)
class Candle:
    """Одна OHLCV-свеча.

    `ts` — время ОТКРЫТИЯ бара в миллисекундах (Bybit отдаёт open time).
    Используется в детекторах и тестах для читаемости. В горячих циклах
    бэктестера работаем с колоночными массивами (см. CandleSeries), а не
    со списком объектов — ради скорости.
    """

    ts: int          # open time, ms (UTC)
    open: float
    high: float
    low: float
    close: float
    volume: float

    @property
    def is_bullish(self) -> bool:
        return self.close > self.open

    @property
    def is_bearish(self) -> bool:
        return self.close < self.open

    @property
    def body_top(self) -> float:
        return max(self.open, self.close)

    @property
    def body_bottom(self) -> float:
        return min(self.open, self.close)


@dataclass(frozen=True, slots=True)
class CandleSeries:
    """Колоночное (SoA) представление серии свечей для быстрых расчётов.

    Все массивы одной длины и выровнены по индексу `i`. Это то, что
    реально гоняют детекторы и бэктестер — никаких per-candle объектов
    в горячем пути. numpy-массивы храним как кортежи кортежей на уровне
    типа недопустимо, поэтому фактическое наполнение делает адаптер
    инфраструктуры (parquet -> numpy); здесь фиксируем контракт полей.
    """

    symbol: str
    timeframe: Timeframe
    ts: tuple[int, ...]
    open: tuple[float, ...]
    high: tuple[float, ...]
    low: tuple[float, ...]
    close: tuple[float, ...]
    volume: tuple[float, ...]

    def __len__(self) -> int:
        return len(self.ts)

    def candle(self, i: int) -> Candle:
        return Candle(
            ts=self.ts[i],
            open=self.open[i],
            high=self.high[i],
            low=self.low[i],
            close=self.close[i],
            volume=self.volume[i],
        )
