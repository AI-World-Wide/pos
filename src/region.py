# -*- coding: utf-8 -*-
"""Country, currency and tax (VAT, GST or sales tax), chosen by the owner in Settings.

The app ships with no country. Until one is picked in Settings, amounts show without a
currency and no tax is added. Picking a country fills in its currency and its usual
standard tax rate; both stay editable, because rates change and some places add local
taxes (US states and cities, Canadian provinces). Check the rate for your business.
"""
from __future__ import annotations

import configparser

from src.translations.ar import T

VAT = ("ضريبة القيمة المضافة", "VAT")
GST = ("ضريبة السلع والخدمات", "GST")
SALES = ("ضريبة المبيعات", "Sales tax")
TAX = ("الضريبة", "Tax")

# (code, Arabic name, English name, currency, usual standard rate in %, tax name (ar, en))
COUNTRIES = [
    ("AE", "الإمارات العربية المتحدة", "United Arab Emirates", "AED", 5, VAT),
    ("SA", "السعودية", "Saudi Arabia", "SAR", 15, VAT),
    ("QA", "قطر", "Qatar", "QAR", 0, TAX),
    ("KW", "الكويت", "Kuwait", "KWD", 0, TAX),
    ("BH", "البحرين", "Bahrain", "BHD", 10, VAT),
    ("OM", "عمان", "Oman", "OMR", 5, VAT),
    ("EG", "مصر", "Egypt", "EGP", 14, VAT),
    ("JO", "الأردن", "Jordan", "JOD", 16, SALES),
    ("LB", "لبنان", "Lebanon", "LBP", 11, VAT),
    ("GB", "المملكة المتحدة", "United Kingdom", "GBP", 20, VAT),
    ("US", "الولايات المتحدة", "United States", "USD", 0, SALES),  # set your state and city rate
    ("CA", "كندا", "Canada", "CAD", 5, GST),                        # add your province's tax if any
    ("IN", "الهند", "India", "INR", 5, GST),
    ("AU", "أستراليا", "Australia", "AUD", 10, GST),
    ("OTHER", "دولة أخرى", "Other", "", 0, TAX),
]
BY_CODE = {c[0]: c for c in COUNTRIES}

_state = {"loaded": False, "rate": 0.0}


def _float(v):
    try:
        return float(str(v).strip())
    except (TypeError, ValueError):
        return None


def _config_rate_percent() -> float:
    """The [vat] rate in config.ini (a fraction such as 0.05), as a percent."""
    from src.database import CONFIG_PATH
    cfg = configparser.ConfigParser()
    cfg.read(CONFIG_PATH, encoding="utf-8")
    r = _float(cfg.get("vat", "rate", fallback="0")) or 0.0
    return r * 100 if r <= 1 else r


def resolve(values: dict) -> dict:
    """What the app uses, from the saved settings: country, currency, tax rate (%) and tax name.

    values: the saved settings {key: value}. A saved currency or rate always wins; a
    country fills the gaps; with neither, the currency is blank and the rate comes from
    config.ini (0 by default). An old `vat_rate` setting (a fraction) is still honoured.
    """
    code = (values.get("country") or "").strip()
    c = BY_CODE.get(code)
    currency = (values.get("currency") or "").strip().upper()
    if not currency and c:
        currency = c[3]
    pct = _float(values.get("vat_percent"))
    if pct is None and c:
        pct = float(c[4])
    if pct is None:
        legacy = _float(values.get("vat_rate"))
        pct = legacy * 100 if legacy is not None and legacy <= 1 else legacy
    if pct is None:
        pct = _config_rate_percent()
    pct = max(0.0, min(100.0, pct))
    tax_ar, tax_en = c[5] if c else TAX
    return {"country": code if c else "", "currency": currency, "vat_percent": pct,
            "tax_name_ar": tax_ar, "tax_name_en": tax_en}


def apply(db) -> dict:
    """Read the settings and make them live: the tax rate for new orders and the labels on
    every screen, receipt and report (currency, tax line). Call at startup and after a save."""
    from src.models import Setting
    values = {s.key: s.value for s in db.query(Setting).filter(
        Setting.key.in_(("country", "currency", "vat_percent", "vat_rate"))).all()}
    r = resolve(values)
    _state["rate"] = r["vat_percent"] / 100.0
    _state["loaded"] = True
    T["currency"] = r["currency"]
    T["vat_5"] = "%s %s%%" % (r["tax_name_ar"], "{:g}".format(r["vat_percent"]))
    T["tax_name"] = r["tax_name_ar"]
    return r


def vat_rate() -> float:
    """The tax rate for new orders, as a fraction (0.05 = 5%)."""
    if not _state["loaded"]:
        try:
            from src.database import get_session
            db = get_session()
            try:
                apply(db)
            finally:
                db.close()
        except Exception:
            return 0.0
    return _state["rate"]
