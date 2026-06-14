"""Перечисления домена SMC. См. docs/smc-spec.md."""

from __future__ import annotations

from enum import Enum


class Timeframe(str, Enum):
    """Таймфреймы проекта. value = интервал Bybit V5 (минуты строкой)."""

    M15 = "15"
    H4 = "240"

    @property
    def milliseconds(self) -> int:
        """Длительность одного бара в миллисекундах."""
        return int(self.value) * 60_000

    @property
    def label(self) -> str:
        return {"15": "15m", "240": "4h"}[self.value]


class Direction(str, Enum):
    """Направление структуры/зоны (рыночный контекст)."""

    BULLISH = "bullish"
    BEARISH = "bearish"

    @property
    def opposite(self) -> Direction:
        return Direction.BEARISH if self is Direction.BULLISH else Direction.BULLISH


class Side(str, Enum):
    """Сторона сделки (исполнение)."""

    LONG = "long"
    SHORT = "short"

    @classmethod
    def from_direction(cls, d: Direction) -> Side:
        return cls.LONG if d is Direction.BULLISH else cls.SHORT


class TrendState(str, Enum):
    """Состояние FSM структуры рынка. См. spec §2."""

    BULLISH = "bullish"
    BEARISH = "bearish"
    RANGE = "range"


class SwingKind(str, Enum):
    """Тип swing-точки. См. spec §1."""

    HIGH = "high"
    LOW = "low"


class StructureEventType(str, Enum):
    """Тип структурного события. См. spec §3."""

    BOS = "bos"      # Break of Structure — продолжение
    CHOCH = "choch"  # Change of Character — разворот


class BreakType(str, Enum):
    """Критерий пробоя уровня. См. spec §3."""

    CLOSE = "close"  # консервативно: закрытие за уровнем
    WICK = "wick"    # агрессивно: фитиль за уровнем


class ZoneState(str, Enum):
    """Жизненный цикл зоны (OB/FVG). См. spec §5–6."""

    FRESH = "fresh"
    TESTED = "tested"
    MITIGATED = "mitigated"
    INVALIDATED = "invalidated"


class LiquiditySide(str, Enum):
    """Сторона ликвидности. См. spec §7."""

    BUYSIDE = "buyside"    # над хаями — стопы шортов
    SELLSIDE = "sellside"  # под лоями — стопы лонгов


class LiquidityKind(str, Enum):
    """Происхождение пула ликвидности. См. spec §7."""

    EQH = "eqh"      # equal highs
    EQL = "eql"      # equal lows
    SWING = "swing"  # ликвидность за одиночным свингом


class SignalStatus(str, Enum):
    """Статус торгового сигнала. См. spec §9."""

    PENDING = "pending"      # ждёт входа в зону
    TRIGGERED = "triggered"  # вход исполнен
    FILLED = "filled"
    STOPPED = "stopped"
    TARGET = "target"
    EXPIRED = "expired"
    REJECTED = "rejected"    # отклонён фильтром (например RR < rr_min)
