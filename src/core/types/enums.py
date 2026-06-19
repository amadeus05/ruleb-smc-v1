"""Перечисления для слоя данных."""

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
