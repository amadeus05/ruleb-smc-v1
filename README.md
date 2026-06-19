# opus-smc

Подкачка исторических свечей с Bybit API в Parquet с инкрементальным кэшем и валидацией.

- **Стек:** Python 3.11+, polars, httpx (async), pydantic
- **Рынок:** Bybit (linear), ТФ 15m / 4h, символы BTC / ETH / SOL
- **Архитектура:** Hexagonal (core / application / infrastructure)

## Структура

```
src/
  core/
    types/        Timeframe и базовые типы
    contracts/    порты (IKlineSource, ICandleStore)
    config/       AppConfig / DataConfig (+ YAML)
  application/    run_data_load — оркестрация подкачки
  infrastructure/ Bybit -> parquet, валидация, интервалы покрытия
scripts/fetch_data.py  CLI подкачки
config.example.yaml    пример конфига (start/end, таймфреймы, символы)
```

## Старт

```bash
pip install -e ".[dev]"
cp config.example.yaml config.yaml
python scripts/fetch_data.py       # или: python scripts/fetch_data.py config.yaml
pytest
```

## Возможности подкачки

- Параллельные запросы к Bybit с общим семафором
- Инкрементальный кэш: не качает уже покрытые диапазоны (meta.json)
- Валидация: выравнивание по сетке ТФ и отчёт о пропусках
- Только закрытые свечи (без незакрытого текущего бара)
