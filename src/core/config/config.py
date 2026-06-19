"""Конфигурация подкачки данных. Pydantic-модели + загрузка из YAML."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import yaml
from pydantic import BaseModel, Field, field_validator

from core.types.enums import Timeframe


class DataConfig(BaseModel):
    """Параметры подкачки данных Bybit -> Parquet."""

    category: str = "linear"  # linear (USDT-перпы) | spot
    symbols: list[str] = Field(default_factory=lambda: ["BTCUSDT", "ETHUSDT", "SOLUSDT"])
    timeframes: list[Timeframe] = Field(default_factory=lambda: [Timeframe.M15, Timeframe.H4])
    start: str = "2023-01-01"  # ISO дата (UTC), включительно
    end: str = "2024-01-01"    # ISO дата (UTC), исключительно
    parquet_dir: Path = Path("data/parquet")
    max_concurrency: int = 8   # параллельных запросов к Bybit для быстрой подкачки

    @field_validator("start", "end")
    @classmethod
    def _valid_date(cls, v: str) -> str:
        datetime.fromisoformat(v)  # бросит при некорректной дате
        return v

    def start_ms(self) -> int:
        return int(datetime.fromisoformat(self.start).replace(tzinfo=timezone.utc).timestamp() * 1000)

    def end_ms(self) -> int:
        return int(datetime.fromisoformat(self.end).replace(tzinfo=timezone.utc).timestamp() * 1000)


class AppConfig(BaseModel):
    """Корневой конфиг приложения."""

    data: DataConfig = Field(default_factory=DataConfig)

    @classmethod
    def load(cls, path: str | Path) -> AppConfig:
        """Загрузить конфиг из YAML-файла."""
        raw = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
        return cls.model_validate(raw)
