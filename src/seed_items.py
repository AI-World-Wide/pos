# -*- coding: utf-8 -*-
"""Read the menu seed for a fresh install.

The repo ships `data/seed/items.csv`, a small generic sample menu (UTF-8, one header
row: name_en,name_ar,price,barcode,category,printer,visible). To load your own menu,
edit that file, or put your own Excel sheet (`.xlsx`) in `data/seed/`: an .xlsx there
is used instead of the CSV. Excel layout: two header rows, then one item per row with
columns A name_en, B name_ar, D price, E barcode, F category, H printer, I visible
(YES/NO). Prices are tax-inclusive sticker prices. Category names must match the
categories in src/translations/ar.py (CATEGORY_AR_NAMES).
"""
from __future__ import annotations

import csv
from pathlib import Path


def seed_file(seed_dir: Path) -> Path | None:
    """Your own .xlsx in the seed folder wins; else the sample CSV; else nothing."""
    xlsx = sorted(p for p in seed_dir.glob("*.xlsx") if not p.name.startswith("~$"))
    if xlsx:
        return xlsx[0]
    csv_path = seed_dir / "items.csv"
    return csv_path if csv_path.exists() else None


def _row(name_en, name_ar, price, barcode, category, printer, visible) -> dict:
    s = lambda v: str(v).strip() if v is not None else ""  # noqa: E731
    return {"name_en": s(name_en), "name_ar": s(name_ar), "price": price, "barcode": s(barcode),
            "category": s(category), "printer": s(printer), "visible": s(visible).upper() == "YES"}


def seed_rows(path: Path) -> list[dict]:
    """[{name_en, name_ar, price (raw), barcode, category, printer, visible (bool)}]."""
    if path.suffix.lower() == ".xlsx":
        from openpyxl import load_workbook
        wb = load_workbook(filename=str(path), data_only=True, read_only=True)
        rows = []
        for r in wb.active.iter_rows(min_row=3, values_only=True):
            if r is None or all(v is None for v in r):
                continue
            r = list(r) + [None] * (9 - len(r))
            rows.append(_row(r[0], r[1], r[3], r[4], r[5], r[7], r[8]))
        return rows
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [_row(d.get("name_en"), d.get("name_ar"), d.get("price"), d.get("barcode"), d.get("category"),
                     d.get("printer"), d.get("visible")) for d in csv.DictReader(f)
                if any((v or "").strip() for v in d.values())]
