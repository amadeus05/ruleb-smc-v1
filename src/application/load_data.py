"""Use-case: подгрузка исторических свечей Bybit -> Parquet.

Оркестрирует источник + репозиторий + валидацию. Реализует все 4 требования:
1) скорость — параллельные окна под общим семафором источника;
2) корректность — выравнивание/непрерывность через validate_candles, отсев незакрытой свечи;
3) логи прогресса по монетам без спама — одна строка-итог на (символ, ТФ);
4) не качать, если диапазон уже есть — missing_ranges по meta покрытия.
"""

from __future__ import annotations

import asyncio
import logging
import time
from datetime import datetime, timezone

from core.config import AppConfig
from core.types.enums import Timeframe

from infrastructure.data.bybit_source import BybitDataSource
from infrastructure.data.parquet_repo import ParquetCandleRepository
from infrastructure.data.validate import validate_candles

log = logging.getLogger("smc.data")


def _fmt_ts(ms: int | None) -> str:
    if ms is None:
        return "—"
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%d %H:%M")


def _align(ms: int, tf_ms: int) -> int:
    """Округлить вниз к сетке ТФ (UTC)."""
    return ms - (ms % tf_ms)


async def _load_one(
    source: BybitDataSource,
    repo: ParquetCandleRepository,
    symbol: str,
    tf: Timeframe,
    start_ms: int,
    end_ms: int,
    now_ms: int,
) -> None:
    tf_ms = tf.milliseconds
    a_start = _align(start_ms, tf_ms)
    # верхняя граница: только закрытые свечи (openTime + tf_ms <= now), и в пределах end.
    a_end = min(_align(end_ms, tf_ms), _align(now_ms, tf_ms))
    tag = f"{symbol} {tf.label}"

    if a_start >= a_end:
        log.warning("%s: пустое окно после выравнивания, пропуск", tag)
        return

    missing = repo.missing_ranges(symbol, tf, a_start, a_end)
    if not missing:
        log.info("%s: уже загружено (cached)", tag)
        return

    t0 = time.perf_counter()
    fetched = 0
    for s, e in missing:
        df = await source.fetch(symbol, tf, s, e)
        repo.save(symbol, tf, df, (s, e))
        fetched += df.height

    full = repo.load(symbol, tf, a_start, a_end)
    report = validate_candles(full, tf_ms) if full is not None else None
    dt = time.perf_counter() - t0

    if report is None or report.n == 0:
        log.warning("%s: данных не получено за %s..%s", tag, _fmt_ts(a_start), _fmt_ts(a_end))
        return

    gap_note = "" if report.is_clean else f", ПРОПУСКИ: {len(report.gaps)} ({report.missing_total} свечей)"
    log.info(
        "%s: %d свечей %s..%s | +%d новых | %.1fs%s",
        tag, report.n, _fmt_ts(report.first_ts), _fmt_ts(report.last_ts), fetched, dt, gap_note,
    )
    if not report.is_clean:
        for g in report.gaps[:5]:
            log.warning("  %s gap: %s -> %s (%d пропущено)", tag, _fmt_ts(g.prev_ts), _fmt_ts(g.next_ts), g.missing)


async def run_data_load(config: AppConfig) -> None:
    """Загрузить все символы × таймфреймы из конфига. Монеты/ТФ идут параллельно,
    но общий семафор источника держит суммарный потолок запросов."""
    data = config.data
    start_ms, end_ms = data.start_ms(), data.end_ms()
    now_ms = int(time.time() * 1000)

    log.info(
        "Старт подгрузки: %s | %s | %s..%s | conc=%d",
        ",".join(data.symbols),
        ",".join(t.label for t in data.timeframes),
        data.start, data.end, data.max_concurrency,
    )

    async with BybitDataSource(category=data.category, max_concurrency=data.max_concurrency) as source:
        repo = ParquetCandleRepository(data.parquet_dir, data.category)
        tasks = [
            _load_one(source, repo, symbol, tf, start_ms, end_ms, now_ms)
            for symbol in data.symbols
            for tf in data.timeframes
        ]
        await asyncio.gather(*tasks)

    log.info("Подгрузка завершена.")
