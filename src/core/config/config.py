"""Конфигурация проекта. Pydantic-модели + загрузка из YAML. См. docs/smc-spec.md §10."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import yaml
from pydantic import BaseModel, Field, field_validator

from core.types.enums import BreakType, Timeframe


class DataConfig(BaseModel):
    """Параметры подкачки данных Bybit -> Parquet.

    Задаёт окно подкачки, таймфреймы и символы. См. запрос пользователя:
    start/end, таймфреймы и символы — всё из конфига.
    """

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


class DetectorConfig(BaseModel):
    """Параметры SMC-детекторов. Сводка — spec §10. Все значения — стартовые гипотезы."""

    swing_lookback: int = 3        # N, сила фрактала (spec §1)
    atr_period: int = 14           # период ATR (spec §4)
    break_type: BreakType = BreakType.CLOSE  # критерий пробоя (spec §3)
    disp_atr_mult: float = 1.5     # k_disp, порог импульса (spec §4)
    disp_max_bars: int = 3         # макс. длина импульса (spec §4)
    ob_body_only: bool = False     # OB по телу или всей свече (spec §5)
    fvg_min_atr: float = 0.25      # мин. ширина FVG в ATR (spec §6)
    eq_atr_tol: float = 0.1        # допуск равенства экстремумов (spec §7)
    sweep_reclaim_bars: int = 2    # реклейм после свипа (spec §7)
    rr_min: float = 2.0            # минимальный risk/reward (spec §9)
    sl_atr_buffer: float = 0.2     # буфер стопа за свипом в ATR (spec §9)


class BacktestConfig(BaseModel):
    """Параметры симуляции исполнения."""

    initial_equity: float = 10_000.0
    risk_per_trade: float = 0.01   # доля капитала на сделку (1%)
    fee_rate: float = 0.00055      # taker fee Bybit (~0.055%)
    slippage_atr: float = 0.05     # проскальзывание в долях ATR
    htf: Timeframe = Timeframe.H4  # таймфрейм биаса
    ltf: Timeframe = Timeframe.M15  # таймфрейм входа


class AppConfig(BaseModel):
    """Корневой конфиг приложения."""

    data: DataConfig = Field(default_factory=DataConfig)
    detector: DetectorConfig = Field(default_factory=DetectorConfig)
    backtest: BacktestConfig = Field(default_factory=BacktestConfig)

    @classmethod
    def load(cls, path: str | Path) -> AppConfig:
        """Загрузить конфиг из YAML-файла."""
        raw = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
        return cls.model_validate(raw)
