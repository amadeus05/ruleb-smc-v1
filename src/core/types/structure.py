"""Структурные типы: swing, BOS/CHoCH, dealing range. См. docs/smc-spec.md §1-3, §8."""

from __future__ import annotations

from dataclasses import dataclass

from .enums import BreakType, Direction, StructureEventType, SwingKind


@dataclass(frozen=True, slots=True)
class SwingPoint:
    """Подтверждённый фрактал. См. spec §1.

    `confirmed_at_index` — индекс бара, на котором свинг становится известен
    (= index + strength). АНТИЛУКАХЕД: использовать свинг можно только начиная
    с этого бара.
    """

    index: int
    ts: int
    price: float
    kind: SwingKind
    strength: int
    confirmed_at_index: int


@dataclass(frozen=True, slots=True)
class StructureEvent:
    """Событие BOS или CHoCH. См. spec §3.

    `displacement_atr` — сила импульса пробоя в единицах ATR (spec §4).
    """

    type: StructureEventType
    direction: Direction
    broken_swing: SwingPoint
    break_index: int
    break_ts: int
    break_type: BreakType
    displacement_atr: float


@dataclass(frozen=True, slots=True)
class DealingRange:
    """Текущий торговый диапазон и его fib-уровни. См. spec §8."""

    high: float
    low: float
    high_index: int
    low_index: int

    @property
    def eq(self) -> float:
        """Equilibrium (50%)."""
        return self.low + 0.5 * (self.high - self.low)

    def retracement(self, level: float) -> float:
        """Доля диапазона для цены (0.0 = low, 1.0 = high)."""
        span = self.high - self.low
        return (level - self.low) / span if span else 0.0

    def is_discount(self, price: float) -> bool:
        return price < self.eq

    def is_premium(self, price: float) -> bool:
        return price > self.eq

    def fib(self, ratio: float) -> float:
        """Цена на уровне ретрейса `ratio` (0.0..1.0 от low к high)."""
        return self.low + ratio * (self.high - self.low)
