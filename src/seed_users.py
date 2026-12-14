# -*- coding: utf-8 -*-
"""Seed the 5 default user accounts + role-based permission matrix.

Every default account starts with the demo PIN 1234 (or POS_PIN_<USERNAME> from the
environment, e.g. POS_PIN_ADMIN, if set before the first start). Change every PIN in
Settings > Users after the first login.
"""
from __future__ import annotations

from werkzeug.security import generate_password_hash

from src.models import Permission, User

DEFAULT_USERS = [
    {"username": "admin",    "name_ar": "المدير",   "role": "admin"},
    {"username": "cashier1", "name_ar": "كاشير 1",  "role": "cashier"},
    {"username": "cashier2", "name_ar": "كاشير 2",  "role": "cashier"},
    {"username": "waiter1",  "name_ar": "نادل 1",   "role": "waiter"},
    {"username": "waiter2",  "name_ar": "نادل 2",   "role": "waiter"},
]


DEFAULT_PIN = "1234"


def _first_pin(username: str) -> str:
    """The PIN from POS_PIN_<USERNAME> if set (4 to 8 digits), else the demo default 1234."""
    import os
    env = os.environ.get("POS_PIN_" + username.upper(), "").strip()
    return env if env.isdigit() and 4 <= len(env) <= 8 else DEFAULT_PIN


PERMISSION_KEYS = [
    "take_order",
    "send_to_kitchen",
    "take_payment",
    "void_line",
    "apply_discount",
    "view_reports",
    "edit_items",
    "manage_users",
    "manage_settings",
    "manage_printers",
]

# Default permission matrix. Admin gets everything; cashier handles money;
# waiter takes orders + sends to kitchen but cannot settle payment.
ROLE_DEFAULTS = {
    "admin":   {k: True for k in PERMISSION_KEYS},
    "cashier": {
        "take_order": True, "send_to_kitchen": True, "take_payment": True,
        "void_line": True, "apply_discount": False, "view_reports": False,
        "edit_items": False, "manage_users": False, "manage_settings": False,
        "manage_printers": False,
    },
    "waiter": {
        "take_order": True, "send_to_kitchen": True, "take_payment": False,
        "void_line": False, "apply_discount": False, "view_reports": False,
        "edit_items": False, "manage_users": False, "manage_settings": False,
        "manage_printers": False,
    },
}


def seed_users_and_permissions(session) -> None:
    existing_usernames = {u.username for u in session.query(User).all()}
    for u in DEFAULT_USERS:
        if u["username"] in existing_usernames:
            continue
        pin = _first_pin(u["username"])
        session.add(User(
            username=u["username"],
            name_ar=u["name_ar"],
            role=u["role"],
            pin_hash=generate_password_hash(pin),
            active=True,
        ))

    existing_perms = {(p.role, p.permission_key) for p in session.query(Permission).all()}
    for role, perms in ROLE_DEFAULTS.items():
        for key, granted in perms.items():
            if (role, key) in existing_perms:
                continue
            session.add(Permission(role=role, permission_key=key, granted=granted))

