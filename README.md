# opus-smc

SMC (Smart Money Concepts) алготрейдинг-бот. Текущая фаза — **бэктест на истории**:
данные тянутся с Bybit API и кладутся в Parquet, далее прогоняются через детекторы и
event-driven бэктестер.

- **Стек:** Python 3.11+, polars, httpx (async), numpy, pydantic
- **Рынок:** Bybit (linear), ТФ 15m / 4h, символы BTC / ETH / SOL
- **Архитектура:** Hexagonal (core / domain / application / infrastructure)

## Source of truth

[`docs/smc-spec.md`](docs/smc-spec.md) — формальное определение всех SMC-понятий
(swing, BOS/CHoCH, OB, FVG, liquidity, premium/discount, A+ setup) с точными формулами
и параметрами. Код обязан соответствовать спеке; изменения логики начинаются там.

## Структура

```
src/
  core/
    types/        доменные типы (Candle, SwingPoint, OrderBlock, FVG, Signal, ...)
    contracts/    порты (IDataSource, ICandleRepository)
    config/       AppConfig / DataConfig / DetectorConfig / BacktestConfig (+ YAML)
  domain/         [next] чистая логика SMC: детекторы + FSM структуры (без IO)
  application/    [next] use-cases: оркестрация, сборка сетапа, risk, прогон
  infrastructure/ [next] адаптеры: Bybit -> parquet, бэктестер, визуализация
docs/smc-spec.md  формальная спека SMC
config.example.yaml  пример конфига (start/end, таймфреймы, символы)
```

## Старт

```bash
pip install -e ".[dev]"          # установка (editable) + dev-инструменты
cp config.example.yaml config.yaml
pytest                            # тесты (по мере появления)
```

## Дорожная карта

- [x] Спека SMC + доменные типы + конфиг
- [ ] Infrastructure: Bybit async data source -> parquet repository (быстрая подкачка)
- [ ] Domain: детекторы (swing -> structure -> OB/FVG/liquidity) + юнит-тесты
- [ ] Application: сборка A+ сетапа (конфиг-DSL) + risk-менеджмент
- [ ] Infrastructure: event-driven бэктестер (latency/slippage/fees) + метрики
- [ ] Визуализация сетапов на графике (opus-smc-**visual**)
- [ ] Walk-forward оптимизация + проверка статзначимости
