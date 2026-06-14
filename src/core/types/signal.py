"""Торговый сигнал — результат сборки A+ сетапа. См. docs/smc-spec.md §9."""

from __future__ import annotations

from dataclasses import dataclass, field

from .enums import Side, SignalStatus, Timeframe


@dataclass(frozen=True, slots=True)
class TakeProfit:
    """Уровень тейк-профита с долей закрываемой позиции."""

    price: float
    portion: float  # доля позиции [0..1], сумма portion по всем TP == 1.0
    label: str = ""  # например "next_buyside_liquidity", "range_high"


@dataclass(slots=True)
class Signal:
    """Сгенерированный сигнал. Изменяемый: status меняется по ходу сделки.

    `conditions` — какие условия сетапа выполнены (для отладки/визуализации,
    spec §9). `rr` рассчитывается до TP1 и фильтруется через rr_min.
    """

    id: str
    symbol: str
    timeframe: Timeframe
    side: Side
    entry: float
    sl: float
    take_profits: list[TakeProfit]
    created_ts: int
    setup_name: str
    rr: float
    conditions: dict[str, bool] = field(default_factory=dict)
    status: SignalStatus = SignalStatus.PENDING

    @property
    def risk_per_unit(self) -> float:
        """Расстояние до стопа на единицу (всегда > 0)."""
        return abs(self.entry - self.sl)

    @property
    def first_target(self) -> float | None:
        return self.take_profits[0].price if self.take_profits else None
