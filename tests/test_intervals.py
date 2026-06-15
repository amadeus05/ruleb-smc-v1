"""Тесты утилит покрытия интервалов (требование «не качать, если диапазон есть»)."""

from infrastructure.data.intervals import covers, merge_intervals, subtract


def test_merge_overlapping_and_adjacent():
    assert merge_intervals([(0, 10), (10, 20)]) == [(0, 20)]  # смежные
    assert merge_intervals([(0, 10), (5, 15)]) == [(0, 15)]   # пересекающиеся
    assert merge_intervals([(0, 5), (10, 15)]) == [(0, 5), (10, 15)]  # раздельные


def test_subtract_full_coverage_returns_empty():
    assert subtract((0, 100), [(0, 100)]) == []
    assert subtract((10, 90), [(0, 100)]) == []


def test_subtract_partial():
    # покрыта середина -> остаются края
    assert subtract((0, 100), [(40, 60)]) == [(0, 40), (60, 100)]
    # покрыт префикс -> остаётся хвост
    assert subtract((0, 100), [(0, 30)]) == [(30, 100)]


def test_subtract_no_coverage():
    assert subtract((0, 100), []) == [(0, 100)]


def test_covers():
    assert covers([(0, 100)], 10, 90) is True
    assert covers([(0, 50)], 10, 90) is False
