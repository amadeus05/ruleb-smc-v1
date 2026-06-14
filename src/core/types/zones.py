"""Зоны и ликвидность: OB, FVG, LiquidityPool, Sweep. См. docs/smc-spec.md §5-7."""

from __future__ import annotations

from dataclasses import dataclass

from .enums import Direction, LiquidityKind, LiquiditySide, ZoneState


@dataclass(slots=True)
class OrderBlock:
    """Order Block. См. spec §5. Изменяемый: state обновляется по ходу прогона."""

    direction: Direction
    top: float
    bottom: float
    origin_index: int
    origin_ts: int
    displacement_atr: float
    volume: float
    state: ZoneState = ZoneState.FRESH

    def contains(self, price: float) -> bool:
        return self.bottom <= price <= self.top

    @property
    def mid(self) -> float:
        return (self.top + self.bottom) / 2


@dataclass(slots=True)
class FairValueGap:
    """Fair Value Gap / imbalance. См. spec §6. Изменяемый: state/fill_pct обновляются."""

    direction: Direction
    top: float
    bottom: float
    index: int  # индекс средней свечи 3-свечного паттерна
    ts: int
    state: ZoneState = ZoneState.FRESH
    fill_pct: float = 0.0

    def contains(self, price: float) -> bool:
        return self.bottom <= price <= self.top

    @property
    def width(self) -> float:
        return self.top - self.bottom


@dataclass(slots=True)
class LiquidityPool:
    """Пул ликвидности (EQH/EQL/swing). См. spec §7. Изменяемый: taken-флаги."""

    side: LiquiditySide
    price: float
    kind: LiquidityKind
    formed_indices: tuple[int, ...]
    taken: bool = False
    taken_index: int | None = None


@dataclass(frozen=True, slots=True)
class Sweep:
    """Снятие ликвидности / стоп-хант. См. spec §7."""

    side: LiquiditySide
    level: float
    sweep_index: int
    sweep_ts: int
    wick_extreme: float  # экстремум фитиля, вышедшего за уровень
    reclaimed: bool      # вернулась ли цена за уровень (подтверждение свипа)
