# -*- coding: utf-8 -*-
"""Idempotent menu seed → SQLite.

Reads the menu seed (data/seed/items.csv, or your own .xlsx in data/seed/, see
src/seed_items.py) and upserts the categories and items into `data/pos.db`.
Prices are imported as tax-inclusive sticker values.

Run:
    python scripts/import_items.py
"""
from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.database import SessionLocal, init_db  # noqa: E402
from src.models import Category, Item  # noqa: E402
from src.translations.ar import (  # noqa: E402
    CATEGORY_AR_NAMES,
    CATEGORY_IS_BEVERAGE,
    CATEGORY_SORT_ORDER,
)

from src.seed_items import seed_file, seed_rows  # noqa: E402

SEED_PATH = seed_file(PROJECT_ROOT / "data" / "seed")


def _normalize_printer(raw: str) -> str:
    return (raw or "").strip()


def _upsert_categories(session) -> dict[str, Category]:
    """Make sure every brief-defined category exists. Return name_en → row."""
    existing = {c.name_en: c for c in session.query(Category).all()}
    for name_en, name_ar in CATEGORY_AR_NAMES.items():
        cat = existing.get(name_en)
        if cat is None:
            cat = Category(
                name_en=name_en,
                name_ar=name_ar,
                sort_order=CATEGORY_SORT_ORDER.get(name_en, 9999),
                is_beverage=CATEGORY_IS_BEVERAGE.get(name_en, 0),
                visible=1,
            )
            session.add(cat)
            existing[name_en] = cat
        else:
            cat.name_ar = name_ar
            cat.sort_order = CATEGORY_SORT_ORDER.get(name_en, 9999)
            cat.is_beverage = CATEGORY_IS_BEVERAGE.get(name_en, 0)
    session.flush()  # make sure new categories have IDs before items reference them
    return existing


def _upsert_items(session, categories: dict[str, Category]) -> tuple[int, int]:
    if SEED_PATH is None:
        raise FileNotFoundError("No menu seed: add data/seed/items.csv or an .xlsx in data/seed/")

    added = updated = 0
    skipped: list[str] = []

    for row_idx, row in enumerate(seed_rows(SEED_PATH), start=1):
        name_en = row["name_en"]
        name_ar = row["name_ar"]
        price_raw = row["price"]
        category_en = row["category"]
        printer_raw = row["printer"]
        visible_raw = "YES" if row["visible"] else "NO"
        barcode = row["barcode"]

        if not name_ar:
            skipped.append(f"row {row_idx}: missing Arabic name")
            continue
        if category_en not in categories:
            skipped.append(f"row {row_idx}: unknown category '{category_en}'")
            continue
        try:
            price = float(price_raw) if price_raw is not None else 0.0
        except (TypeError, ValueError):
            skipped.append(f"row {row_idx}: invalid price '{price_raw}'")
            continue

        cat = categories[category_en]
        # Idempotency key: (category, name_en, name_ar, price), so a menu where
        # (category, name_en) repeats still imports every row exactly once.
        existing = (
            session.query(Item)
            .filter(
                Item.category_id == cat.id,
                Item.name_en == (name_en or None),
                Item.name_ar == name_ar,
                Item.price_inclusive == price,
            )
            .first()
        )
        if existing is None:
            session.add(Item(
                category_id=cat.id,
                name_ar=name_ar,
                name_en=name_en or None,
                price_inclusive=price,
                barcode=barcode or None,
                kitchen_station=_normalize_printer(printer_raw),
                visible=1 if visible_raw == "YES" else 0,
            ))
            added += 1
        else:
            existing.name_ar = name_ar
            existing.price_inclusive = price
            existing.barcode = barcode or None
            existing.kitchen_station = _normalize_printer(printer_raw)
            existing.visible = 1 if visible_raw == "YES" else 0
            updated += 1

    if skipped:
        print(f"  Skipped {len(skipped)} row(s):")
        for s in skipped:
            print(f"   - {s}")
    return added, updated


def main() -> None:
    init_db()
    with SessionLocal() as session:
        categories = _upsert_categories(session)
        added, updated = _upsert_items(session, categories)
        session.commit()

    cat_count = len(categories)
    total = added + updated
    print(f"Imported: {total} items ({added} new, {updated} updated) across {cat_count} categories.")


if __name__ == "__main__":
    main()
