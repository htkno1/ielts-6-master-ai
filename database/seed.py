"""CLI: seed content catalogs and knowledge base into the configured database.

Run from the project root with PYTHONPATH=.:backend:
    python -m database.seed
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT))

from app.db.session import get_db, init_db  # noqa: E402
from app.services.seed import seed_all  # noqa: E402


def main() -> None:
    init_db()
    db = next(get_db())
    counts = seed_all(db)
    for name, count in counts.items():
        print(f"{name}: {count} new row(s)")


if __name__ == "__main__":
    main()
