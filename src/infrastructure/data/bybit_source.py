"""Источник свечей Bybit V5 (REST). Быстрая параллельная подгрузка истории.

Ключевые особенности Bybit V5 /v5/market/kline:
- свечи возвращаются в ОБРАТНОМ порядке (новейшие первыми) — разворачиваем;
- максимум 1000 свечей за запрос;
- поля строки: [startTime, open, high, low, close, volume, turnover] (всё строками).

Скорость достигается детерминированными окнами по 1000 свечей, которые запускаются
параллельно под общим семафором (а не последовательным курсором). Семафор один на
экземпляр источника → общий потолок одновременных запросов соблюдается и при подгрузке
нескольких монет/ТФ сразу.
"""

from __future__ import annotations

import asyncio
import logging
import random

import httpx
import polars as pl

from core.types.enums import Timeframe

log = logging.getLogger("smc.data.bybit")

BASE_URL = "https://api.bybit.com"
KLINE_PATH = "/v5/market/kline"
MAX_LIMIT = 1000  # макс. свечей за один запрос Bybit

# Колоночная схема нашего «сырого» DataFrame свечей.
OHLCV_SCHEMA = {
    "ts": pl.Int64,        # openTime, ms (UTC)
    "open": pl.Float64,
    "high": pl.Float64,
    "low": pl.Float64,
    "close": pl.Float64,
    "volume": pl.Float64,
    "turnover": pl.Float64,
}

# retCode Bybit, которые имеет смысл повторить (rate limit / временные).
_RETRYABLE_RET_CODES = {10006, 10016, 10018}
_RETRYABLE_STATUS = {429, 403, 500, 502, 503, 504}


class BybitError(Exception):
    def __init__(self, ret_code: int, ret_msg: str) -> None:
        super().__init__(f"Bybit retCode={ret_code}: {ret_msg}")
        self.ret_code = ret_code


def _backoff(attempt: int, base: float = 0.5, cap: float = 10.0) -> float:
    """Экспоненциальный backoff с джиттером."""
    return min(cap, base * (2**attempt)) + random.uniform(0.0, 0.25)


class BybitDataSource:
    """Асинхронный источник klines Bybit с параллелизмом и ретраями."""

    def __init__(
        self,
        category: str = "linear",
        max_concurrency: int = 8,
        max_retries: int = 5,
        timeout: float = 20.0,
    ) -> None:
        self.category = category
        self.max_retries = max_retries
        self._sem = asyncio.Semaphore(max_concurrency)
        self._client = httpx.AsyncClient(
            base_url=BASE_URL,
            timeout=httpx.Timeout(timeout),
            limits=httpx.Limits(max_connections=max_concurrency, max_keepalive_connections=max_concurrency),
            headers={"User-Agent": "opus-smc/0.1"},
        )

    async def aclose(self) -> None:
        await self._client.aclose()

    async def __aenter__(self) -> BybitDataSource:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.aclose()

    async def fetch(self, symbol: str, timeframe: Timeframe, start_ms: int, end_ms: int) -> pl.DataFrame:
        """Подгрузить свечи в окне [start_ms, end_ms). Возвращает выровненный, отсортированный,
        уникальный DataFrame по схеме OHLCV_SCHEMA. Параллелит окна под общим семафором.
        """
        if start_ms >= end_ms:
            return pl.DataFrame(schema=OHLCV_SCHEMA)

        tf_ms = timeframe.milliseconds
        span = MAX_LIMIT * tf_ms
        windows = []
        ws = start_ms
        while ws < end_ms:
            we = min(ws + span, end_ms)
            windows.append((ws, we))
            ws = we

        tasks = [self._fetch_window(symbol, timeframe.value, ws, we, tf_ms) for ws, we in windows]
        chunks = await asyncio.gather(*tasks)

        rows: list[list] = []
        for chunk in chunks:
            rows.extend(chunk)
        if not rows:
            return pl.DataFrame(schema=OHLCV_SCHEMA)

        df = (
            pl.DataFrame(rows, schema=["ts", "open", "high", "low", "close", "volume", "turnover"], orient="row")
            .cast(OHLCV_SCHEMA)  # строки Bybit -> числа
            .unique(subset="ts", keep="first")
            .filter((pl.col("ts") >= start_ms) & (pl.col("ts") < end_ms))
            .sort("ts")
        )
        return df

    async def _fetch_window(self, symbol: str, interval: str, ws: int, we: int, tf_ms: int) -> list[list]:
        """Один запрос окна. end = we - tf_ms, т.к. граница Bybit включительна (избегаем нахлёста)."""
        params = {
            "category": self.category,
            "symbol": symbol,
            "interval": interval,
            "start": ws,
            "end": we - tf_ms,
            "limit": MAX_LIMIT,
        }
        last_exc: Exception | None = None
        for attempt in range(self.max_retries):
            try:
                async with self._sem:
                    r = await self._client.get(KLINE_PATH, params=params)
            except (httpx.TransportError, httpx.TimeoutException) as e:
                last_exc = e
                await asyncio.sleep(_backoff(attempt))
                continue

            if r.status_code == 200:
                data = r.json()
                ret_code = data.get("retCode")
                if ret_code == 0:
                    return data["result"]["list"]  # newest-first; порядок чиним при merge/sort
                last_exc = BybitError(ret_code, data.get("retMsg", ""))
                if ret_code in _RETRYABLE_RET_CODES:
                    await asyncio.sleep(_backoff(attempt))
                    continue
                raise last_exc  # неретраиваемая ошибка API

            if r.status_code in _RETRYABLE_STATUS:
                last_exc = httpx.HTTPStatusError(f"HTTP {r.status_code}", request=r.request, response=r)
                await asyncio.sleep(_backoff(attempt))
                continue
            r.raise_for_status()

        assert last_exc is not None
        raise last_exc
