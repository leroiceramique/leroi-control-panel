#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات وحدة v224 — لوحة التحكم (بلا قاعدة بيانات وبلا خادم).

تغطي: الثوابت والتوافق، تعشية التواريخ، تجزئة سجل التدقيق المتسلسل،
عرض الدفعات، وقواعد التحقق الصرفة. تعمل في CI بلا أي اعتماد خارجي.
التشغيل: python -m pytest -q tests/test_v224_units.py
"""
import json
import os
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_ROOT = _HERE.parent
sys.path.insert(0, str(_ROOT))

# بلا رابط قاعدة ولا Render — الاستيراد فقط بلا init_db
os.environ.pop("PANEL_DB_URL", None)
os.environ.pop("DATABASE_URL", None)
os.environ.pop("RENDER", None)
os.environ.setdefault("PANEL_DB", str(_HERE / "_unit_panel.db"))

import control_panel as cp  # noqa: E402


# ── عقد التكامل ──

def test_integration_api_version_matches_contract():
    doc = (_ROOT / "INTEGRATION_API.md").read_text(encoding="utf-8")
    m = None
    for line in doc.splitlines():
        if line.strip().startswith("API_CONTRACT_VERSION:"):
            m = line.split(":")[1].strip()
            break
    assert m, "INTEGRATION_API.md بلا سطر API_CONTRACT_VERSION"
    assert cp.INTEGRATION_API_VERSION == m


def test_plans_have_labels_and_durations():
    assert set(cp.PLANS) == {"trial", "monthly", "yearly", "permanent"}
    assert cp.PLANS["permanent"][1] is None
    assert cp.PLANS["monthly"][1] == 30
    assert cp.PLANS["yearly"][1] == 365
    assert cp.PLANS["trial"][1] == 14


def test_pay_methods_catalog_complete():
    assert set(cp.PAY_METHODS) == {"cash", "transfer", "baridimob", "check", "other"}
    assert all(isinstance(v, str) and v for v in cp.PAY_METHODS.values())


# ── تعشية التواريخ ──

def test_clean_date_accepts_iso_and_rejects_garbage():
    assert cp._clean_date("2026-12-02") == "2026-12-02"
    assert cp._clean_date(" 2026-12-02 ") == "2026-12-02"
    assert cp._clean_date("02/12/2026") == ""
    assert cp._clean_date("") == ""
    assert cp._clean_date(None) == ""
    assert cp._clean_date("2026-13-40") == ""


# ── سجل التدقيق المتسلسل — التجزئة الصرفة ──

def _mk_row(i, ts, action, prev):
    import hashlib
    body = cp._chain_json({"ts": ts, "actor": "owner", "action": action,
                           "company_id": 1, "entity": "e" + str(i),
                           "before": None, "after": {"n": i}})
    h = hashlib.sha256((prev + "|" + body).encode("utf-8")).hexdigest()
    return {"id": i, "ts": ts, "actor": "owner", "action": action, "company_id": 1,
            "entity": "e" + str(i), "before_json": "", "after_json": json.dumps({"n": i}),
            "prev_hash": prev, "hash": h}


def test_chain_entry_body_is_deterministic():
    r = _mk_row(1, "2026-12-02T10:00:00", "payment_recorded", "")
    b1 = cp._chain_entry_body(r)
    b2 = cp._chain_entry_body(r)
    assert b1 == b2
    # ترتيب المفاتيح ثابت (sort_keys) — أي إعادة تمثيل لا تغير الهاش
    assert json.loads(b1)["action"] == "payment_recorded"


def test_pay_view_labels():
    p = {"id": "pay_x", "company_id": 1, "plan": "monthly", "amount": 5000.0,
         "currency": "DZD", "method": "baridimob", "paid_at": "2026-12-02",
         "confirmed_by": "أمين", "status": "confirmed", "sync_status": "synced",
         "sync_detail": "", "created_at": "2026-12-02T10:00:00",
         "confirmed_at": "2026-12-02T10:05:00"}
    v = cp._pay_view(p)
    assert v["method_label"] == "بريدي موب"
    assert v["plan_label"] == "شهري"
    assert v["sync_label"] == "مثبت في التطبيق"


def test_pay_view_unknown_sync_falls_back_to_raw():
    p = {"id": "p", "plan": "trial", "method": "cash", "sync_status": "weird"}
    assert cp._pay_view(p)["sync_label"] == "weird"


# ── حارس الكتابة (منطق صرف — بلا تشغيل خادم) ──

def test_write_guard_allows_when_permanent_db_connected():
    cp._db_status["degraded"] = False
    cp._db_status["ephemeral"] = False
    assert cp._degraded_guard() is None


def test_write_guard_refuses_ephemeral_on_render():
    cp._db_status["degraded"] = False
    cp._db_status["ephemeral"] = True
    os.environ["RENDER"] = "1"
    try:
        g = cp._degraded_guard()
        assert g is not None and g.status == 503
    finally:
        os.environ.pop("RENDER", None)


def test_write_guard_refuses_degraded():
    cp._db_status["degraded"] = True
    cp._db_status["ephemeral"] = False
    g = cp._degraded_guard()
    assert g is not None and g.status == 503
    cp._db_status["degraded"] = False


def test_ephemeral_refusal_off_outside_render():
    """خارج Render (تطوير محلي) الوضع المؤقت لا يقفل الكتابة."""
    cp._db_status["ephemeral"] = True
    os.environ.pop("RENDER", None)
    assert cp._degraded_guard() is None
    cp._db_status["ephemeral"] = False


# ── مخطط قاعدة اللوحة ──

def test_schemas_include_payments_and_audit_chain():
    for schema in (cp.SQLITE_SCHEMA, cp.PG_SCHEMA):
        assert "CREATE TABLE IF NOT EXISTS payments" in schema
        assert "CREATE TABLE IF NOT EXISTS audit_chain" in schema
        assert "prev_hash" in schema and "hash" in schema
    # المفتاح الأساسي يختلف بين المحركين كما هو معتمد في الملف
    assert "INTEGER PRIMARY KEY AUTOINCREMENT" in cp.SQLITE_SCHEMA
    assert "SERIAL PRIMARY KEY" in cp.PG_SCHEMA


def test_backup_dump_includes_new_tables():
    import inspect
    src = inspect.getsource(cp.backup_dump)
    assert "payments" in src and "audit_chain" in src


def test_backup_restore_includes_new_tables():
    import inspect
    src = inspect.getsource(cp.backup_restore)
    assert "INSERT INTO payments" in src
    assert "INSERT INTO audit_chain" in src
