"""CLI: подгрузка исторических свечей Bybit -> Parquet по конфигу.

Запуск:
    python scripts/fetch_data.py [config.yaml]

Если путь не указан — берётся config.yaml, при его отсутствии config.example.yaml.
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from core.config import AppConfig  # noqa: E402
from application.load_data import run_data_load  # noqa: E402
from infrastructure.logging import setup_logging  # noqa: E402


def _resolve_config(argv: list[str]) -> Path:
    if len(argv) > 1:
        return Path(argv[1])
    if (ROOT / "config.yaml").exists():
        return ROOT / "config.yaml"
    return ROOT / "config.example.yaml"


def main() -> None:
    setup_logging()
    cfg_path = _resolve_config(sys.argv)
    config = AppConfig.load(cfg_path)
    asyncio.run(run_data_load(config))


if __name__ == "__main__":
    main()
