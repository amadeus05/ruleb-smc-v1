"""Порты (интерфейсы) для адаптеров инфраструктуры."""

from .ports import ICandleStore, IKlineSource, Interval

__all__ = ["ICandleStore", "IKlineSource", "Interval"]
