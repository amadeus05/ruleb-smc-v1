"""Тесты валидации свечей: выравнивание и непрерывность."""

import polars as pl
import pytest

from infrastructure.data.validate import DataValidationError, validate_candles

TF = 900_000  # 15m в ms


def _series(timestamps: list[int]) -> pl.DataFrame:
    n = len(timestamps)
    return pl.DataFrame(
        {
            "ts": timestamps,
            "open": [1.0] * n,
            "high": [1.0] * n,
            "low": [1.0] * n,
            "close": [1.0] * n,
            "volume": [1.0] * n,
            "turnover": [1.0] * n,
        }
    )


def test_clean_continuous_series():
    df = _series([0, TF, 2 * TF, 3 * TF])
    rep = validate_candles(df, TF)
    assert rep.n == 4
    assert rep.is_clean
    assert rep.first_ts == 0
    assert rep.last_ts == 3 * TF


def test_detects_gap():
    # пропущена свеча на 2*TF
    df = _series([0, TF, 3 * TF, 4 * TF])
    rep = validate_candles(df, TF)
    assert not rep.is_clean
    assert len(rep.gaps) == 1
    assert rep.gaps[0].missing == 1
    assert rep.gaps[0].prev_ts == TF
    assert rep.gaps[0].next_ts == 3 * TF


def test_misalignment_raises():
    # 100 не кратно сетке ТФ -> фатально
    df = _series([0, TF, 2 * TF + 100])
    with pytest.raises(DataValidationError):
        validate_candles(df, TF)


def test_empty_series():
    rep = validate_candles(_series([]), TF)
    assert rep.n == 0
    assert rep.is_clean
