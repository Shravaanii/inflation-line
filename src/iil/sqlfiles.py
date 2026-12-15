"""Load the project's SQL from the sql/ folder.

Every query the app and the pipeline run lives in a .sql file, so the SQL is easy to read and review.
Placeholders like {year} are filled in with sql("name", year=2026); values are always numbers or
fixed names chosen in code, never raw user text.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

SQL_DIR = Path(__file__).resolve().parents[2] / "sql"


@lru_cache(maxsize=None)
def _read(name: str) -> str:
    text = (SQL_DIR / f"{name}.sql").read_text(encoding="utf-8")
    lines = [ln for ln in text.splitlines() if not ln.lstrip().startswith("--")]
    return " ".join(" ".join(lines).split())


def sql(file: str, /, **params) -> str:
    q = _read(file)
    return q.format(**params) if params else q


def script(name: str) -> list[str]:
    """A file of several statements (for the pipeline), split on semicolons."""
    return [s.strip() for s in sql(name).split(";") if s.strip()]
