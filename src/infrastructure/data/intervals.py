"""Утилиты для работы с интервалами покрытия данных (ms, полуоткрытые [start, end)).

Чистые функции без зависимостей — отвечают за требование «не качать, если диапазон
уже есть»: считаем, какие куски запрошенного окна ещё не покрыты.
"""

from __future__ import annotations

Interval = tuple[int, int]  # [start, end), миллисекунды


def merge_intervals(intervals: list[Interval]) -> list[Interval]:
    """Слить пересекающиеся и смежные интервалы. Смежные ([a,b)+[b,c)) объединяются."""
    if not intervals:
        return []
    ordered = sorted(intervals)
    merged: list[Interval] = [ordered[0]]
    for s, e in ordered[1:]:
        ls, le = merged[-1]
        if s <= le:  # пересечение или смежность
            merged[-1] = (ls, max(le, e))
        else:
            merged.append((s, e))
    return merged


def subtract(whole: Interval, covered: list[Interval]) -> list[Interval]:
    """Вернуть части `whole`, не покрытые ни одним интервалом из `covered`."""
    start, end = whole
    if start >= end:
        return []
    gaps: list[Interval] = []
    cursor = start
    for s, e in merge_intervals(covered):
        if e <= start or s >= end:
            continue
        s, e = max(s, start), min(e, end)
        if s > cursor:
            gaps.append((cursor, s))
        cursor = max(cursor, e)
    if cursor < end:
        gaps.append((cursor, end))
    return gaps


def covers(covered: list[Interval], start: int, end: int) -> bool:
    """Полностью ли [start, end) покрыто."""
    return not subtract((start, end), covered)
