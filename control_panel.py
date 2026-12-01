#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""═════════════════════════════════════════════════════════════════
لوحة تحكم الشركات — الإصدار P7 (ختم 7)
تطبيق مستقل واحد الملف يديره المالك:
  • الشركات (تطبيقات فرعية): كل شركة = تطبيق خاص بعمالها، بمفتاح تكامل
    ورابط خدمة ورابط قاعدة بيانات اختياري.
  • صلاحيات ميزات تطبيق المخزون لكل شركة: تشغيل/إطفاء كل ميزة + حدود
    رقمية (أقصى عمال، أقصى منتجات) — وتُدفع فعلياً إلى تطبيق الشركة.
  • الاشتراكات: خطة (تجريبي/شهري/سنوي/دائم) + السعر + التواريخ + الأيام
    المتبقية + حالة حية (سارية / تنتهي قريباً / منتهية) — ونسخة الاشتراك
    تُدفع مع الإعدادات ليُطفئ التطبيق الميزات المدفوعة عند الانتهاء.
  • الدفع الفعلي (لا شكلي): POST إلى بوابة التكامل في خدمة الشركة
    (X-Integration-Key) أو — كاحتياط — كتابة مباشرة في قاعدة الشركة
    (app_settings عبر psycopg2). كل دفع يُسجَّل بنتيجته الحقيقية.
  • فحص حي: اختبار خدمة الشركة + قاعدتها وعرض النتيجة كما هي.
  • سجل نشاط كامل + محاولات دخول محمية بقفل مؤقت.
  • خ3 — الجديد في هذا الإصدار:
    1) المسار /companies يعمل على النشر المستقل أيضاً (كل المسارات
       مسجّلة على الجذر وتحت /companies معاً) — أُصلح خطأ 404.
    2) تخزين دائم: PANEL_DB_URL (Postgres خارجي مثل Neon/Supabase) —
       بيانات اللوحة لا تُمسح عند نشر Render أو سبات الخطة المجانية.
    3) زر نسخة احتياطية/استعادة JSON داخل اللوحة (سجل النشاط).
  • خ4 — الجديد في هذا الإصدار (علاج خطأ 500 عند تسجيل الدخول):
    1) لا 500 صامت: أي عطل يعود رسالة عربية مقروءة تعرضها صفحة الدخول
       مباشرة بدل «HTTP 500» — مع سبب عطل القاعدة الحقيقي.
    2) فحص ذاتي: /health يعرض حالة القاعدة (storage / db_ok / db_error)،
       وشريط تحذير أحمر أعلى اللوحة عند تعذر القاعدة أو التخزين المؤقت.
    3) تدهور آمن: تعذر قاعدة PANEL_DB_URL عند الإقلاع (3 محاولات) يقلّع
       اللوحة على SQLite بدل سقوط الخدمة كاملة، حتى يُصحّح الرابط.
    4) ترميز كلمة مرور القاعدة ذات الرموز (@ : / ? #) تلقائياً عند الاتصال.
    5) كتابة سجل النشاط (audit) لم تعد تُسقط الدخول عند فشلها، وسجل
       المالك التالف يعطي «كلمة مرور غير صحيحة» بدل انهيار الطلب.
  • خ5 — الجديد في هذا الإصدار (علاج ثقل اللوحة):
    1) سرعة: اتصال قاعدة واحد معاد استخدامه لكل العمليات بدل فتح اتصال
       جديد (مصافحة TLS + دخول) مع كل نقرة — مع قواعد Neon الخارجية
       كان كل فتح يكلف مئات أجزاء الثانية تتراكم بوضوح في كل عملية.
    2) إعادة اتصال تلقائية صامتة عند قطع الاتصال بعد سبات الخدمة أو
       سبات Neon، وفحص SELECT 1 بعد خمول طويل.
    3) keep-alive: نبضة كل 10 دقائق إلى الرابط العام (RENDER_EXTERNAL_URL
       أو KEEP_ALIVE_URLS) تمنع نوم خدمة Render، ونبضة SELECT 1 تمنع
       سبات حساب Neon — وKEEP_ALIVE=0 يعطله كلياً.
  • خ6 — الجديد في هذا الإصدار (النقد الصريح وعلاجه):
    1) قائمة الشركات كانت نمط N+1: استعلامان لكل شركة (اشتراك + آخر دفع)
       — مع 10 شركات نحو 21 استعلاماً متتالياً على Neon = ثوانٍ طويلة
       في كل عرض. صارت 3 استعلامات إجمالاً مهما كبر عدد الشركات.
    2) كل قراءة كانت ترسل COMMIT فارغاً (معاملة بلا تغيير) — رحلة
       شبكة مهدرة مع كل استعلام. الآن COMMIT للكتابة فقط.
    3) ضريبة مصادقة في كل طلب (استعلاما الجلسة واسم المالك) — صارت
       في ذاكرة قصيرة (30/60 ثانية) والخروج يسري فوراً.
    4) سجل النشاط يُكتب في خيط خفي — لا يطيل زمن أي عملية.
    5) عمليات القاعدة المتزامنة تُنفَّذ خارج حلقة الأحداث — طلب ثقيل
       لم يعد يعطل بقية الطلبات أو نبضة keep-alive.
    6) gzip للاستجابات النصية الكبيرة — الصفحة والـ JSON أصغر 4-6 مرات.
    7) خيارات TCP keepalive على اتصال Postgres — لا يموت بصمت بعد سبات Neon.
  • خ7 — الجديد في هذا الإصدار (أمان اللوحة من فاحص الإنترنت ومن الاستعادة نفسها):
    1) قفل الدخول يفهم البروكسي: على Render كل الزوار كانوا يظهرون بعنوان
       البروكسي نفسه — أي 5 محاولات خاطئة من أي فاحص إنترنت كانت تقفل دخول
       المالك نفسه 10 دقائق. الآن يُقرأ IP الحقيقي من X-Forwarded-For
       (العنوان الذي سجّله بروكسي المنصة) فالقفل يعاقب المهاجم وحده.
    2) إعادة تعيين كلمة المرور: تبويب «الحساب» داخل اللوحة (يطلب الحالية
       ويُسقط كل الجلسات) + طوارئ نسيان تام: ADMIN_PASSWORD_RESET=1 مع
       ADMIN_PASSWORD عند إقلاع Render تعيد ضبط كلمة مرور المالك.
    3) الاستعادة تحافظ على المالك: استعادة نسخة احتياطية قديمة لم تعد تسحب
       كلمة مرور المالك القديمة من الملف بصمت — كلمة المرور الحالية تبقى
       كما هي، وحساب المالك يُستورد من النسخة فقط إذا كانت اللوحة بلا مالك.
    4) وضع التدهور يمنع الكتابة: عند قلوع اللوحة على SQLite المؤقت (تعذر
       PANEL_DB_URL) تصبح الإضافة/التعديل/الحذف/النسخ/الاستعادة مرفوضة
       برسالة واضحة — لا بيانات جديدة تُكتب في مكان سيُمسح بالنشر.
    5) إخفاء الأسرار من رسائل الواجهة: أي رابط (قد يحوي اسم مستخدم وكلمة
       مرور قاعدة) يظهر في رسالة عطل يُستبدل بـ [رابط-مخفي] قبل العرض.
    6) رأس الأمان X-Requested-With إلزامي حتى في الدخول والتأسيس، وذاكرة
       محاولات الدخول تُنظف دورياً بدل النمو بلا حد مع الفاحصين.
    7) حُذف ذكر الملف الملغى INTEGRATION_BOT_PATCH.py من تبويب الميزات —
       التكامل مدمج في تطبيق الشركة (v218 وما بعده) بلا أي ملف إضافي.
  • خ8 — الجديد في هذا الإصدار (علاج تجمّد «جارِ التحميل…» عند فتح تفاصيل
    الشركة — بلاغ فيديو 2026-12-01: الشاشة تبقى بلا استجابة بينما بقية
    التبويبات تعمل):
    1) مهلة قاعدة حقيقية: statement_timeout=12 ثانية وlock_timeout=4
       ثوانٍ على كل اتصال Postgres — كان الاستعلام على اتصال مات بصمت
       (سبات Neon أو انقطاع شبكة صامت) يبقى معلقاً دقائق طويلة وهو حاصل
       على قفل الاتصال المشترك _pg_lock، فتقف اللوحة كلها والشاشة على
       «جارِ التحميل…» إلى الأبد.
    2) استعادة ذاتية: يُلغى الاستعلام المعلق بعد 12 ثانية، يستعيد الكود
       اتصالاً جديداً ويعيد المحاولة مرة واحدة تلقائياً — وإلا رسالة عطل
       مقروءة بدل تعليق أبدي.
    3) تفاصيل الشركة استعلام مجمّع واحد (كانت تفتح قفل الاتصال المشترك
       وتغلقه 4 مرات متتالية: الشركة + الميزات + سجلها + دفعاتها) —
       أسرع وأقل تعرضاً للتزاحم مع خيوط audit ونبضة keep-alive.
    4) مهلة واجهة 35 ثانية (AbortController) + تنبيه مبكر بعد 8 ثوانٍ
       أن الشبكة بطيئة وما زلنا ننتظر + شاشة خطأ فيها زر «أعد المحاولة»
       بدل دوّامة أبدية — في فتح التفاصيل وكل استدعاءات اللوحة.
    5) لا فرض sslmode=require على قواعد localhost/IP مباشر — قواعد
       الشبكة الداخلية بلا SSL تعمل الآن، والقواعد السحابية كما هي.
  • خ9 — الجديد في هذا الإصدار (لقطة 2026-12-01: «column "company_id"
    does not exist» عند فتح تفاصيل الشركة + توجيه المالك: التحكم الفعلي
    في تطبيقات الشركات والدفع يدوي فقط):
    1) ترحيل تلقائي للمخطط عند كل إقلاع بPostgres: جدول قاعدة Neon
       الحية أُنشئ بنسخة أقدم من المخطط فبقي بلا عمود company_id في
       audit_log — CREATE TABLE IF NOT EXISTS لا يعدّل جدولاً موجوداً —
       ففشلت كل كتابات السجل صامتة منذ البداية («لا أحداث بعد») وفتح
       التفاصيل يخطئ. الآن تُقارن أعمدة كل جدول بالمخطط المعتمد ويُضاف
       الناقص تلقائياً (ALTER TABLE ADD COLUMN) — علاج نهائي ذاتي لأي
       انحراف مخطط مستقبلي بلا تدخل يدوي ولا SQL يدوي.
    2) التحكم الفعلي بتنفيذ: حمولة الدفع تحمل company_status — تطبيق
       الشركة (خ9) يمنع كل واجهاته عند «موقوف» برسالة واضحة، ويقيّد
       الميزات الثلاث عشرة فعلياً حسب مساراتها، ويطبّق الحدود الرقمية
       (max_workers/max_products) — الإيقاف والتشغيل زرا اللوحة نفسهما.
    3) الدفع يدوي فقط: الواجهة تذكّر فقط بوجوب الدفع قبل انتهاء
       الصلاحية (بانر ذهبي في تطبيق الشركة، وشاشة إيقاف عند التوقف
       اليدوي من اللوحة) — لا بوابات مالية ولا إيقاف تلقائي عند
       انتهاء الاشتراك، وصار نص تبويب الاشتراك يقول ذلك صراحة.
الأمان: كلمة مرور المالك PBKDF2-HMAC-SHA256 (200k)، جلسات موقّعة
HMAC في كوكي HttpOnly، رأس X-Requested-With على كل تعديل.
التشغيل: PORT=8080 ADMIN_PASSWORD=... python control_panel.py
═════════════════════════════════════════════════════════════════"""
import asyncio
import gzip
import hashlib
import hmac
import json
import logging
import os
import re
import secrets
import sqlite3
import sys
import threading
import time
from datetime import date, datetime, timedelta, timezone
from urllib.parse import quote as _urlquote

from aiohttp import web, ClientSession, ClientTimeout

try:
    import psycopg2
    import psycopg2.extras
except Exception:  # الدفع المباشر والتخزين الدائم اختياريان — بلا المكتبة يبقى SQLite
    psycopg2 = None

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("PANEL_DB") or os.path.join(APP_DIR, "panel_data.db")
PORT = int(os.environ.get("PORT", "8080"))
ADMIN_PASSWORD_ENV = os.environ.get("ADMIN_PASSWORD", "").strip()
# خ7: طوارئ نسيان كلمة المرور — ضبط 1 مع ADMIN_PASSWORD الجديدة عند الإقلاع
# يعيد ضبط كلمة مرور المالك ويُسقط كل الجلسات. يُحذف المتغير بعد الدخول.
ADMIN_RESET_PW = os.environ.get("ADMIN_PASSWORD_RESET", "").strip().lower() \
    in ("1", "true", "yes")
# خ3: رابط Postgres خارجي دائم (Neon/Supabase/أي postgres). عند ضبطه تصبح
# كل بيانات اللوحة في قاعدة خارجية لا يمسحها نشر Render ولا سبات الخطة المجانية.
PANEL_DB_URL = (os.environ.get("PANEL_DB_URL")
                or os.environ.get("DATABASE_URL") or "").strip()
USE_PG = PANEL_DB_URL.startswith(("postgres://", "postgresql://"))
SESSION_DAYS = 14
PBKDF2_ITERS = 200_000
PANEL_VERSION = "P10 (ختم 10 — تسلسل JSON آمن: أعمدة القاعدة الحية القديمة TIMESTAMPTZ تعود datetime من RealDictCursor فسقطت تفاصيل الشركة بـ«عطل من الخادم: Object of type datetime is not JSON serializable» — كل خرج JSON الآن يمر على _json_default فيتحول التاريخ إلى ISO تلقائياً وتنزيل النسخة الاحتياطية كذلك، بلا انقطاع على أي نوع عمود مستقبلي. السابق ختم 9: ترحيل تلقائي لمخطط القاعدة علاجاً لعطل التفاصيل + تحكم فعلي بإيقاف/تشغيل/تقييد تطبيق الشركة + تذكير اشتراك فقط بلا أي دفع إلزامي)"

# خ4: حالة قاعدة اللوحة الحية — تُعرض في /health وفي شريط أعلى اللوحة،
# حتى يعرف المالك سبب أي عطل من المتصفح مباشرة بلا سجلات Render.
_db_status = {"mode": "sqlite", "ok": None, "error": "", "degraded": False}

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s [PANEL] %(levelname)s %(message)s")
log = logging.getLogger("panel")

if USE_PG and psycopg2 is None:
    log.error("PANEL_DB_URL مضبوط لكن psycopg2 غير مثبت — التراجع إلى SQLite المحلي.")
    USE_PG = False
if not USE_PG and PANEL_DB_URL:
    log.warning("PANEL_DB_URL لا يبدأ بـ postgres:// أو postgresql:// — تم تجاهله؛ "
                "التخزين يبقى SQLite محلياً.")

# ── كتالوج ميزات تطبيق المخزون (افتراضي لكل شركة جديدة) ──
# kind: bool = مفتاح تشغيل/إطفاء، limit = حد رقمي يفرضه تطبيق الشركة
DEFAULT_FEATURES = [
    ("inventory_read",  "عرض المخزون",            "رؤية المنتجات والكميات",              "bool",  True),
    ("inventory_write", "تسجيل دخول/خروج المخزون", "إضافة وتعديل حركة المنتجات",         "bool",  True),
    ("orders",          "إدارة الطلبات",           "إنشاء ومتابعة الطلبات",               "bool",  True),
    ("readings",        "آخر القراءات",            "سجل عمليات القراءة",                  "bool",  True),
    ("movement",        "حركة المخزون",            "الحركة الزمنية للمخزون",              "bool",  True),
    ("reports",         "التقارير",                "تقارير الأداء والإحصائيات",           "bool",  True),
    ("excel_export",    "تصدير Excel",             "تنزيل البيانات بصيغة Excel",          "bool",  True),
    ("photo_upload",    "رفع الصور",               "صور المنتجات ومستندات الحركة",        "bool",  True),
    ("alerts_pulse",    "نبض المخزون",             "تنبيهات النقص والحد الأدنى",          "bool",  True),
    ("google_login",    "الدخول بجوجل",            "تسجيل دخول العمال بحساب جوجل",        "bool",  False),
    ("workers_mgmt",    "إدارة العمال",            "إضافة العمال وصلاحياتهم",             "bool",  True),
    ("max_workers",     "أقصى عدد للعمال",         "حد العمال المسموح في تطبيق الشركة",   "limit", 10),
    ("max_products",    "أقصى عدد للمنتجات",       "حد المنتجات المسموح في المخزون",      "limit", 500),
]
FEATURE_CATALOG = {k: {"label": lb, "desc": ds, "kind": kd, "default": dv}
                   for k, lb, ds, kd, dv in DEFAULT_FEATURES}
LIMIT_MIN, LIMIT_MAX = 1, 1_000_000

# ── خطط الاشتراك: (الاسم، مدة افتراضية بالأيام أو None للدائم) ──
PLANS = {
    "trial":     ("تجريبي", 14),
    "monthly":   ("شهري", 30),
    "yearly":    ("سنوي", 365),
    "permanent": ("دائم", None),
}

# ═══════════════ طبقة التخزين: SQLite محلي أو Postgres خارجي دائم ═══════════════

SQLITE_SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS admin_user (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    username TEXT NOT NULL,
    pw_salt TEXT NOT NULL,
    pw_hash TEXT NOT NULL,
    iterations INTEGER NOT NULL,
    created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY,
    expires_at TEXT NOT NULL,
    created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS companies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    contact TEXT DEFAULT '',
    service_url TEXT DEFAULT '',
    db_url TEXT DEFAULT '',
    integration_key TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active',
    notes TEXT DEFAULT '',
    created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS company_features (
    company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    key TEXT NOT NULL,
    value TEXT NOT NULL,
    PRIMARY KEY (company_id, key));
CREATE TABLE IF NOT EXISTS subscriptions (
    company_id INTEGER PRIMARY KEY REFERENCES companies(id) ON DELETE CASCADE,
    plan TEXT NOT NULL,
    price REAL DEFAULT 0,
    start_date TEXT DEFAULT '',
    end_date TEXT DEFAULT '',
    note TEXT DEFAULT '',
    updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    action TEXT NOT NULL,
    company_id INTEGER,
    details TEXT DEFAULT '',
    ip TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS push_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    company_id INTEGER,
    ok INTEGER NOT NULL,
    method TEXT DEFAULT '',
    detail TEXT DEFAULT '');
"""

PG_SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS admin_user (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    username TEXT NOT NULL,
    pw_salt TEXT NOT NULL,
    pw_hash TEXT NOT NULL,
    iterations INTEGER NOT NULL,
    created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY,
    expires_at TEXT NOT NULL,
    created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS companies (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    contact TEXT DEFAULT '',
    service_url TEXT DEFAULT '',
    db_url TEXT DEFAULT '',
    integration_key TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active',
    notes TEXT DEFAULT '',
    created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS company_features (
    company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    key TEXT NOT NULL,
    value TEXT NOT NULL,
    PRIMARY KEY (company_id, key));
CREATE TABLE IF NOT EXISTS subscriptions (
    company_id INTEGER PRIMARY KEY REFERENCES companies(id) ON DELETE CASCADE,
    plan TEXT NOT NULL,
    price REAL DEFAULT 0,
    start_date TEXT DEFAULT '',
    end_date TEXT DEFAULT '',
    note TEXT DEFAULT '',
    updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS audit_log (
    id SERIAL PRIMARY KEY,
    ts TEXT NOT NULL,
    action TEXT NOT NULL,
    company_id INTEGER,
    details TEXT DEFAULT '',
    ip TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS push_log (
    id SERIAL PRIMARY KEY,
    ts TEXT NOT NULL,
    company_id INTEGER,
    ok INTEGER NOT NULL,
    method TEXT DEFAULT '',
    detail TEXT DEFAULT '');
"""


def _pg_dsn():
    dsn = PANEL_DB_URL
    # خ8: لا نفرض sslmode=require على قاعدة محلية/داخلية (localhost أو
    # عنوان IP مباشر) — لا تدعم SSL أصلاً وفرضها يكسر الاتصال. القواعد
    # السحابية (Neon/Supabase/Render) تبقى مع sslmode=require كما هي.
    if "sslmode=" not in dsn:
        m = re.match(r"^(postgres(?:ql)?://[^/@]+@)([^/:]+)(:\d+)?(/|$)", dsn)
        host = m.group(2).lower() if m else ""
        if host in ("localhost", "127.0.0.1", "::1", "0.0.0.0") or host.startswith("[::1]"):
            dsn += ("&" if "?" in dsn else "?") + "connect_timeout=10"
        else:
            dsn += ("&" if "?" in dsn else "?") + "sslmode=require&connect_timeout=10"
    elif "connect_timeout=" not in dsn:
        dsn += ("&" if "?" in dsn else "?") + "connect_timeout=10"
    return dsn


_DSN_RE = re.compile(r"^(postgres(?:ql)?://)([^:@/]+):(.+)@(.+)$")


def _dsn_fixed(dsn):
    """خ4: كلمة مرور القاعدة التي تحوي رموزاً (@ : / ? #) تعطب الرابط —
    نعيد بناءه مع ترميز كلمة المرور مئوياً ثم نحاول مجدداً.
    regex يفصل عند آخر @ حتى لا يخدعنا رمز / داخل كلمة المرور (urlsplit يفشل هنا)."""
    m = _DSN_RE.match(dsn)
    if not m:
        return dsn
    scheme, user, pw, rest = m.groups()
    return scheme + _urlquote(user, safe="") + ":" + _urlquote(pw, safe="") + "@" + rest


def _pg_err(e):
    """نص خطأ مقروء مع إخفاء كلمة المرور إن ظهرت داخل الرسالة."""
    s = str(e)
    m = _DSN_RE.match(PANEL_DB_URL)
    if m and m.group(3):
        s = s.replace(m.group(3), "***")
    return s[:300]


def _mark_db(ok, err=""):
    """خ4: تحديث حالة القاعدة الحية المعروضة في /health وشريط اللوحة."""
    _db_status["ok"] = ok
    if err:
        _db_status["error"] = (err or "")[:300]
    _db_status["mode"] = "postgres" if USE_PG else "sqlite"


_pg_pool = {"cn": None, "cr": None, "last": 0.0}
_pg_lock = threading.RLock()
_PG_PING_IDLE = 30.0  # ثواني خمول بعدها نفحص الاتصال بـ SELECT 1 قبل الاستخدام


class _PgConn:
    """غلاف psycopg2 يتصرف مثل اتصال sqlite3 داخل الكود (خ5):
    • إعادة استخدام اتصال واحد حي لكل العمليات بدل فتح اتصال جديد
      (مصافحة TLS + دخول) مع كل نقرة — هذا كان سبب ثقل اللوحة بوضوح
      مع قواعد Neon/Supabase الخارجية: كل عملية كانت تفتح اتصالاً.
    • قفل RLock يحمي الاتصال المشترك بين خيط الواجهة وخيوط
      run_in_executor (فحص الاتصال و features_effective).
    • فحص SELECT 1 بعد خمول يتجاوز 30 ثانية، وإعادة اتصال تلقائية
      بمحاولة واحدة داخل execute عند قطع الاتصال بعد سبات Render
      أو سبات Neon — بلا خطأ يظهر للمستخدم.
    • يحوّل العلامة ? تلقائياً إلى %s ويضيف RETURNING id لإدخالات
      الجداول ذات المفتاح التسلسلي كما في P3/P4.
    """
    _WITH_ID = ("companies", "audit_log", "push_log")

    def __init__(self, dsn):
        self._dsn = dsn
        self._cn = None
        self._cr = None
        self._ret = None
        self._dirty = False  # خ6: COMMIT للكتابة فقط — القراءة توفر رحلة شبكة

    @staticmethod
    def _reset():
        """إغلاق الاتصال المخزن كلياً (اتصال ميت بعد السبات)."""
        for k in ("cn", "cr"):
            try:
                if _pg_pool[k] is not None:
                    _pg_pool[k].close()
            except Exception:
                pass
            _pg_pool[k] = None

    def _connect(self):
        """اتصال جديد — محاولتان: الرابط كما هو ثم بكلمة مرور مرمّزة."""
        if psycopg2 is None:
            _mark_db(False, "psycopg2 غير مثبت في الخدمة — أضف psycopg2-binary "
                            "إلى requirements.txt ثم أعد النشر")
            raise RuntimeError(_db_status["error"])
        dsns = [self._dsn]
        fx = _dsn_fixed(self._dsn)
        if fx != self._dsn:
            dsns.append(fx)
        last = None
        for dsn in dsns:
            try:
                cn = psycopg2.connect(dsn, keepalives=1, keepalives_idle=25,
                                      keepalives_interval=5, keepalives_count=3)
                # خ8: مهلة قاعدة حقيقية — كان الاستعلام على اتصال مات بصمت
                # (سبات Neon أو انقطاع شبكة) يبقى معلقاً دقائق طويلة وهو
                # حاصل على _pg_lock فتقف اللوحة كلها على «جارِ التحميل…».
                # الآن: أي استعلام أطول من 12 ثانية يُلغى ويستعيد الكود
                # اتصالاً جديداً تلقائياً (إعادة المحاولة الموجودة في execute).
                try:
                    sc = cn.cursor()
                    sc.execute("SET statement_timeout = 12000")
                    sc.execute("SET lock_timeout = 4000")
                    sc.execute("SET idle_in_transaction_session_timeout = 20000")
                    cn.commit()
                    sc.close()
                except Exception:
                    pass   # خادم رفض الضبط — لا تعطّل الاتصال بسببه
                _pg_pool["cn"] = cn
                _pg_pool["cr"] = cn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
                _pg_pool["last"] = time.time()
                return cn
            except Exception as e:
                last = e
        _mark_db(False, "فشل الاتصال بقاعدة اللوحة: " + _pg_err(last))
        raise RuntimeError(_db_status["error"])

    def __enter__(self):
        _pg_lock.acquire()
        try:
            cn = _pg_pool["cn"]
            if cn is None or cn.closed:
                cn = self._connect()
            elif (time.time() - _pg_pool["last"]) > _PG_PING_IDLE:
                try:
                    p = cn.cursor()
                    p.execute("SELECT 1")
                    p.close()
                    _pg_pool["last"] = time.time()
                except Exception:
                    self._reset()
                    cn = self._connect()
            self._cn = cn
            self._cr = _pg_pool["cr"]
            if self._cr is None:
                self._cr = cn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
                _pg_pool["cr"] = self._cr
            _mark_db(True)
            return self
        except Exception:
            _pg_lock.release()
            raise

    def __exit__(self, et, ev, tb):
        try:
            if et is None:
                if self._dirty:   # خ6: لا COMMIT فارغ بعد قراءة خالصة
                    self._dirty = False
                    try:
                        self._cn.commit()
                    except Exception as e:
                        log.warning("تعذر إتمام commit: %s", _pg_err(e))
            else:
                try:
                    self._cn.rollback()
                except Exception:
                    pass
            _pg_pool["last"] = time.time()
        finally:
            _pg_lock.release()
        return False

    @staticmethod
    def _sql(sql):
        q = str(sql).replace("?", "%s")
        low = q.lstrip().lower()
        if low.startswith("insert into") and "returning" not in low:
            for t in _PgConn._WITH_ID:
                pre = "insert into " + t
                if low.startswith(pre) and low[len(pre):][:1] in (" ", "("):
                    q += " RETURNING id"
                    break
        return q

    def execute(self, sql, params=()):
        q = self._sql(sql)
        try:
            self._cr.execute(q, tuple(params))
        except (psycopg2.OperationalError, psycopg2.InterfaceError):
            # خ5: اتصال ميت بعد السبات — أعد الاتصال وكرر العملية مرة واحدة
            self._reset()
            self._cn = self._connect()
            self._cr = _pg_pool["cr"]
            self._cr.execute(q, tuple(params))
        if not q.lstrip().lower().startswith("select"):
            self._dirty = True     # خ6
        self._ret = None
        if "returning" in q.lower():
            self._ret = self._cr.fetchone()
        _pg_pool["last"] = time.time()
        return self

    @property
    def lastrowid(self):
        try:
            return int(self._ret["id"]) if self._ret else 0
        except Exception:
            return 0

    def fetchone(self):
        r = self._cr.fetchone()
        return dict(r) if r is not None else None

    def fetchall(self):
        return [dict(r) for r in self._cr.fetchall()]

    def commit(self):
        try:
            self._cn.commit()
        except Exception as e:
            log.warning("تعذر إتمام commit: %s", _pg_err(e))
        _pg_pool["last"] = time.time()

    def executescript(self, script):
        for stmt in [s.strip() for s in script.split(";") if s.strip()]:
            self._cr.execute(stmt)
        self._dirty = True


def _conn():
    if USE_PG:
        return _PgConn(_pg_dsn())
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    _mark_db(True)
    return c


def _secret():
    with _conn() as c:
        r = c.execute("SELECT value FROM meta WHERE key='session_secret'").fetchone()
        if r:
            return r["value"]
        s = secrets.token_hex(48)
        c.execute("INSERT INTO meta (key, value) VALUES ('session_secret', ?)", (s,))
        c.commit()
        return s


# خ9: الأعمدة المضافة للمخطط بعد أن أُنشئت قواعد حية بإصدارات أقدم —
# تُضاف تلقائياً عند الإقلاع (ALTER TABLE ADD COLUMN). الأعمدة NOT NULL
# بلا افتراضيات أساسية في كل نسخة فلا حاجة لترحيلها.
_PG_MIGRABLE = {
    "companies": [("contact", "TEXT DEFAULT ''"), ("service_url", "TEXT DEFAULT ''"),
                  ("db_url", "TEXT DEFAULT ''"),
                  ("status", "TEXT NOT NULL DEFAULT 'active'"),
                  ("notes", "TEXT DEFAULT ''")],
    "subscriptions": [("price", "REAL DEFAULT 0"), ("start_date", "TEXT DEFAULT ''"),
                      ("end_date", "TEXT DEFAULT ''"), ("note", "TEXT DEFAULT ''")],
    "audit_log": [("company_id", "INTEGER"), ("details", "TEXT DEFAULT ''"),
                  ("ip", "TEXT DEFAULT ''")],
    "push_log": [("company_id", "INTEGER"), ("method", "TEXT DEFAULT ''"),
                 ("detail", "TEXT DEFAULT ''")],
}


def _pg_migrate_schema():
    """خ9: ترحيل تلقائي للمخطط — هذا سبب عطل تفاصيل الشركة في اللقطة
    (2026-12-01: column "company_id" does not exist): جدول قاعدة Neon
    الحية أُنشئ بنسخة أقدم من PG_SCHEMA وكان بلا عمود company_id، وCREATE
    TABLE IF NOT EXISTS لا يعدّل جدولاً موجوداً فبقي عتيقاً — كل كتابات
    السجل كانت تفشل صامتة منذ البداية وفتح التفاصيل يخطئ. نقارن أعمدة كل
    جدول بالمخطط المعتمد ونضيف الناقص تلقائياً — إصلاح نهائي ذاتي لأي
    انحراف مخطط مستقبلي بلا تدخل يدوي."""
    with _conn() as c:
        for tname, cols in _PG_MIGRABLE.items():
            have = {r["column_name"] for r in c.execute(
                "SELECT column_name FROM information_schema.columns "
                "WHERE table_schema = current_schema() AND table_name = ?",
                (tname,)).fetchall()}
            if not have:
                continue   # الجدول غير موجود أصلاً — سينشأ كاملاً من PG_SCHEMA
            for col, decl in cols:
                if col not in have:
                    log.warning("[MIGRATE] جدول %s بلا عمود %s — أُضيف تلقائياً", tname, col)
                    c.execute("ALTER TABLE %s ADD COLUMN %s %s" % (tname, col, decl))


def init_db():
    global USE_PG
    if USE_PG:
        # خ4: قواعد Neon/Supabase بطيئة الإصابة عند إقلاع الخدمة — 3 محاولات
        # وإن فشلت كلها تقلع اللوحة على SQLite المحلي بدل سقوط الخدمة كاملة،
        # ويظهر السبب الحقيقي في /health وشريط اللوحة.
        if not _pg_init_retries():
            log.error("تعذر فتح PANEL_DB_URL — تقلّع اللوحة مؤقتاً على SQLite المحلي "
                      "(بياناته مؤقتة على Render) حتى يُصحّح الرابط. السبب: "
                      + str(_db_status["error"]))
            USE_PG = False
            _db_status["degraded"] = True   # خ4: يعمل على SQLite بدل القاعدة الدائمة
    with _conn() as c:
        c.executescript(PG_SCHEMA if USE_PG else SQLITE_SCHEMA)
        c.execute("DELETE FROM sessions WHERE expires_at < ?", (_now_iso(),))
        c.commit()
    if USE_PG:
        try:
            _pg_migrate_schema()   # خ9: علاج انحراف المخطط نهائياً وبلا تدخل
        except Exception:
            log.exception("فشل الترحيل التلقائي للمخطط — اللوحة تعمل والأعمدة "
                          "الناقصة ستظهر في نقاطها بقراءة الواجهة المحدّثة")
    _mark_db(True)
    if ADMIN_PASSWORD_ENV and not admin_exists():
        admin_create("owner", ADMIN_PASSWORD_ENV)
        log.info("أُنشئ المالك من ADMIN_PASSWORD تلقائياً")


def _pg_init_retries(attempts=3, wait=2.0):
    err = ""
    for i in range(attempts):
        try:
            with _conn() as c:
                c.execute("SELECT 1")
            return True
        except Exception as e:
            err = _pg_err(e)
            log.warning("محاولة قاعدة اللوحة %d/%d فشلت: %s", i + 1, attempts, err)
            if i < attempts - 1:
                time.sleep(wait)
    _db_status["error"] = "فشل الاتصال بعد " + str(attempts) + " محاولات: " + err
    _mark_db(False, _db_status["error"])
    return False


def _now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _today():
    return date.today()


# ═══════════════ المصادقة ═══════════════

def _hash_pw(pw, salt, iters):
    return hashlib.pbkdf2_hmac("sha256", pw.encode("utf-8"),
                               bytes.fromhex(salt), iters).hex()


def admin_exists():
    with _conn() as c:
        return c.execute("SELECT 1 FROM admin_user WHERE id=1").fetchone() is not None


def admin_create(username, pw):
    salt = secrets.token_hex(16)
    h = _hash_pw(pw, salt, PBKDF2_ITERS)
    with _conn() as c:
        c.execute("INSERT INTO admin_user (id, username, pw_salt, pw_hash, iterations, created_at) "
                  "VALUES (1, ?, ?, ?, ?, ?)", (username, salt, h, PBKDF2_ITERS, _now_iso()))
        c.commit()
    _admin_cache["name"] = None   # خ6


def admin_verify(pw):
    with _conn() as c:
        r = c.execute("SELECT * FROM admin_user WHERE id=1").fetchone()
    if not r:
        return None
    try:
        ok = hmac.compare_digest(
            _hash_pw(pw, r["pw_salt"], int(r["iterations"] or PBKDF2_ITERS)),
            r["pw_hash"])
    except (ValueError, TypeError) as e:
        # خ4: سجل مالك تالف (مثل استعادة نسخة معطوبة) — رسالة واضحة بدل 500
        log.error("سجل المالك تالف — أعد تأسيس اللوحة أو استعد نسخة سليمة: %s", e)
        return None
    return r["username"] if ok else None


def admin_set_password(pw):
    """خ7: إعادة ضبط كلمة مرور المالك الحالي دون تغيير اسمه —
    تُستخدم في تغيير كلمة المرور من اللوحة وفي طوارئ ADMIN_PASSWORD_RESET."""
    salt = secrets.token_hex(16)
    h = _hash_pw(pw, salt, PBKDF2_ITERS)
    with _conn() as c:
        c.execute("UPDATE admin_user SET pw_salt=?, pw_hash=?, iterations=? WHERE id=1",
                  (salt, h, PBKDF2_ITERS))
        c.commit()


def _sign(s):
    return hmac.new(_secret().encode(), s.encode("utf-8"), hashlib.sha256).hexdigest()


# خ6: ذاكرة جلسات قصيرة — تحذف استعلامي المصادقة من كل طلب (4 رحلات
# شبكة إلى Neon في كل نقرة). الخروج يمسح المفتاح فوراً بلا نافذة.
_sess_cache = {}          # token -> (ok, checked_at)
_SESS_CACHE_TTL = 30.0


def session_create():
    token = secrets.token_urlsafe(32)
    exp = (datetime.now(timezone.utc) + timedelta(days=SESSION_DAYS)).strftime("%Y-%m-%dT%H:%M:%SZ")
    with _conn() as c:
        c.execute("INSERT INTO sessions (token, expires_at, created_at) VALUES (?, ?, ?)",
                  (token, exp, _now_iso()))
        c.commit()
    _sess_cache[token] = (True, time.time())
    return token + "." + _sign(token)


def session_valid(cookie_val):
    if not cookie_val or "." not in cookie_val:
        return None
    token = cookie_val.rsplit(".", 1)[0]
    if not hmac.compare_digest(_sign(token), cookie_val.rsplit(".", 1)[1]):
        return None
    now = time.time()
    ent = _sess_cache.get(token)
    if ent and (now - ent[1]) < _SESS_CACHE_TTL:
        return bool(ent[0])     # خ6: بلا استعلام قاعدة في كل طلب
    with _conn() as c:
        r = c.execute("SELECT 1 FROM sessions WHERE token=? AND expires_at > ?",
                      (token, _now_iso())).fetchone()
    ok = bool(r)
    _sess_cache[token] = (ok, now)
    if len(_sess_cache) > 500:
        _sess_cache.clear()
    return ok


def session_destroy(cookie_val):
    if not cookie_val or "." not in cookie_val:
        return
    token = cookie_val.rsplit(".", 1)[0]
    with _conn() as c:
        c.execute("DELETE FROM sessions WHERE token=?", (token,))
        c.commit()
    _sess_cache.pop(token, None)   # خ6


def sessions_wipe():
    """خ7: إسقاط كل الجلسات فوراً — بعد تغيير/إعادة تعيين كلمة مرور المالك
    حتى لا تبقى جلسة مفتوحة في متصفح آخر بنفس الكوكي القديم."""
    with _conn() as c:
        c.execute("DELETE FROM sessions")
        c.commit()
    _sess_cache.clear()


# قفل بسيط ضد التخمين: 5 فشل لكل IP → 10 دقائق
_login_fails = {}


def _locked(ip):
    f = _login_fails.get(ip)
    return bool(f and f[1] > time.time() and f[0] >= 5)


def _fail(ip):
    f = _login_fails.get(ip) or [0, 0.0]
    f[0] += 1
    f[1] = time.time() + 600 if f[0] >= 5 else 0.0
    _login_fails[ip] = f
    # خ7: تنظيف دوري — فاحصو الإنترنت يملأون الذاكرة بعناوين بلا حد
    if len(_login_fails) > 400:
        now = time.time()
        for k in [k for k, v in _login_fails.items() if v[1] and v[1] < now]:
            _login_fails.pop(k, None)


def _clear(ip):
    _login_fails.pop(ip, None)


# ═══════════════ منطق الشركات والميزات والاشتراكات ═══════════════

def companies_list():
    """خ6: 3 استعلامات إجمالاً مهما كبر عدد الشركات — كانت القائمة نمط N+1:
    استعلامان لكل شركة (اشتراك + آخر دفع)، أي 21 استعلاماً متتالياً مع
    10 شركات = ثوانٍ من «جارِ التحميل» في كل عرض على Neon."""
    with _conn() as c:
        rows = [dict(r) for r in c.execute("SELECT * FROM companies ORDER BY id").fetchall()]
        subs = {}
        for r in c.execute("SELECT * FROM subscriptions").fetchall():
            subs[r["company_id"]] = dict(r)
        pushes = {}
        for r in c.execute("SELECT * FROM push_log WHERE id IN "
                           "(SELECT MAX(id) FROM push_log GROUP BY company_id)").fetchall():
            pushes[r["company_id"]] = dict(r)
    for co in rows:
        co["subscription"] = sub_view(subs.get(co["id"]))
        co["last_push"] = pushes.get(co["id"])
    return rows


def company_get(cid):
    with _conn() as c:
        r = c.execute("SELECT * FROM companies WHERE id=?", (cid,)).fetchone()
    if not r:
        return None
    co = dict(r)
    co["subscription"] = sub_view(sub_get(cid))
    co["last_push"] = last_push(cid)
    return co


def company_create(data):
    name = str(data.get("name") or "").strip()
    if not name:
        return (None, "اسم الشركة مطلوب.")
    if len(name) > 80:
        return (None, "الاسم طويل — 80 حرفاً كحد أقصى.")
    contact = str(data.get("contact") or "").strip()[:120]
    service_url = _clean_url(data.get("service_url"), ("http://", "https://"))
    db_url = _clean_url(data.get("db_url"), ("postgres://", "postgresql://"))
    if data.get("service_url") and not service_url:
        return (None, "رابط الخدمة يجب أن يبدأ بـ http:// أو https://")
    if data.get("db_url") and not db_url:
        return (None, "رابط القاعدة يجب أن يبدأ بـ postgres:// أو postgresql://")
    if db_url and psycopg2 is None:
        return (None, "مكتبة psycopg2 غير مثبتة على هذا الخادم — احذف رابط القاعدة أو ثبّتها.")
    key = secrets.token_urlsafe(24)
    with _conn() as c:
        cur = c.execute("INSERT INTO companies (name, contact, service_url, db_url, "
                        "integration_key, notes, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (name, contact, service_url, db_url, key,
                         str(data.get("notes") or "").strip()[:300], _now_iso()))
        cid = cur.lastrowid
        c.commit()
    return (company_get(cid), None)


def company_edit(cid, data):
    co = company_get(cid)
    if not co:
        return (None, "الشركة غير موجودة.")
    name = str(data.get("name") if data.get("name") is not None
               else co["name"]).strip()[:80] or co["name"]
    contact = str(data.get("contact") if data.get("contact") is not None
                  else co["contact"]).strip()[:120]

    def _pick(field, current, prefixes, err_msg):
        """تعديل جزئي: الحقل الغائب يبقى كما هو، والفارغ يمحو صريحاً."""
        if field not in data:
            return (current, None)
        v = str(data.get(field) or "").strip()
        if not v:
            return ("", None)
        v = _clean_url(v, prefixes)
        if not v:
            return (None, err_msg)
        return (v, None)

    service_url, e1 = _pick("service_url", co["service_url"] or "",
                            ("http://", "https://"),
                            "رابط الخدمة يجب أن يبدأ بـ http:// أو https://")
    if e1:
        return (None, e1)
    db_url, e2 = _pick("db_url", co["db_url"] or "",
                       ("postgres://", "postgresql://"),
                       "رابط القاعدة يجب أن يبدأ بـ postgres:// أو postgresql://")
    if e2:
        return (None, e2)
    if db_url and psycopg2 is None:
        return (None, "مكتبة psycopg2 غير مثبتة — احذف رابط القاعدة أو ثبّتها.")
    status = data.get("status") if data.get("status") in ("active", "paused") else co["status"]
    notes = str(data.get("notes") if data.get("notes") is not None
                else co["notes"]).strip()[:300]
    with _conn() as c:
        c.execute("UPDATE companies SET name=?, contact=?, service_url=?, db_url=?, "
                  "status=?, notes=? WHERE id=?",
                  (name, contact, service_url, db_url, status, notes, cid))
        c.commit()
    return (company_get(cid), None)


def company_delete(cid):
    with _conn() as c:
        r = c.execute("SELECT name FROM companies WHERE id=?", (cid,)).fetchone()
        if not r:
            return (False, "الشركة غير موجودة.")
        c.execute("DELETE FROM companies WHERE id=?", (cid,))
        c.commit()
    return (True, None)


def key_regen(cid):
    new = secrets.token_urlsafe(24)
    with _conn() as c:
        c.execute("UPDATE companies SET integration_key=? WHERE id=?", (new, cid))
        c.commit()
    return new


def _clean_url(v, prefixes):
    v = str(v or "").strip()
    if not v:
        return ""
    return v if v.startswith(prefixes) else ""


def features_effective(cid):
    """الخريطة الفعالة = كتالوج الافتراضي مغطى بتجاوزات الشركة."""
    eff = {k: dict(v) for k, v in FEATURE_CATALOG.items()}
    with _conn() as c:
        for r in c.execute("SELECT key, value FROM company_features WHERE company_id=?",
                           (cid,)).fetchall():
            if r["key"] in eff:
                try:
                    eff[r["key"]]["value"] = json.loads(r["value"])
                except Exception:
                    pass
    for k, v in eff.items():
        v["key"] = k
        v.setdefault("value", v.pop("default"))
    return eff


def company_detail(cid):
    """خ8: تفاصيل الشركة استحواذ واحد على قفل الاتصال المشترك بدل 4 —
    كانت نقطة التفاصيل تفتح القفل وتغلقه أربع مرات متتالية، فتتزاحم مع
    خيوط audit ونبضة keep-alive وتطول على الشبكات البطيئة."""
    co = company_get(cid)
    if not co:
        return None
    ps = pushes_list(10)
    return {"company": co,
            "features": features_effective(cid),
            "audit": audit_list(30, cid),
            "pushes": [p for p in ps if p["company_id"] == cid]}


def features_save(cid, incoming):
    co = company_get(cid)
    if not co:
        return (None, "الشركة غير موجودة.")
    inc = incoming.get("features") if isinstance(incoming.get("features"), dict) else {}
    saved = []
    for k, v in inc.items():
        if k not in FEATURE_CATALOG:
            return (None, "ميزة غير معروفة: " + str(k))
        kind = FEATURE_CATALOG[k]["kind"]
        if kind == "bool":
            val = bool(v)
        else:
            try:
                val = int(v)
            except (TypeError, ValueError):
                return (None, "قيمة الحد «" + FEATURE_CATALOG[k]["label"] + "» يجب أن تكون رقماً.")
            if not (LIMIT_MIN <= val <= LIMIT_MAX):
                return (None, "الحد «" + FEATURE_CATALOG[k]["label"] + "» خارج النطاق ("
                        + str(LIMIT_MIN) + " إلى " + str(LIMIT_MAX) + ").")
        saved.append((k, json.dumps(val, ensure_ascii=False)))
    with _conn() as c:
        for k, jv in saved:
            c.execute("INSERT INTO company_features (company_id, key, value) VALUES (?, ?, ?) "
                      "ON CONFLICT (company_id, key) DO UPDATE SET value=excluded.value",
                      (cid, k, jv))
        c.commit()
    return (features_effective(cid), None)


def sub_get(cid):
    with _conn() as c:
        r = c.execute("SELECT * FROM subscriptions WHERE company_id=?", (cid,)).fetchone()
    return dict(r) if r else None


def sub_save(cid, data):
    co = company_get(cid)
    if not co:
        return (None, "الشركة غير موجودة.")
    plan = str(data.get("plan") or "").strip()
    if plan not in PLANS:
        return (None, "خطة غير معروفة — الخيارات: تجريبي، شهري، سنوي، دائم.")
    try:
        price = round(float(data.get("price") or 0), 2)
    except (TypeError, ValueError):
        return (None, "السعر يجب أن يكون رقماً.")
    if price < 0:
        return (None, "السعر لا يكون سالباً.")
    start = _clean_date(data.get("start_date"))
    end = _clean_date(data.get("end_date"))
    if plan == "permanent":
        end = ""
    elif not end:
        return (None, "حدد تاريخ انتهاء الاشتراك (أو اختر خطة «دائم»).")
    if plan != "permanent" and start and end and end < start:
        return (None, "تاريخ الانتهاء قبل تاريخ البدء.")
    with _conn() as c:
        c.execute("INSERT INTO subscriptions (company_id, plan, price, start_date, end_date, "
                  "note, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?) "
                  "ON CONFLICT (company_id) DO UPDATE SET plan=excluded.plan, "
                  "price=excluded.price, start_date=excluded.start_date, "
                  "end_date=excluded.end_date, note=excluded.note, updated_at=excluded.updated_at",
                  (cid, plan, price, start, end, str(data.get("note") or "").strip()[:200],
                   _now_iso()))
        c.commit()
    return (sub_view(sub_get(cid)), None)


def _clean_date(v):
    v = str(v or "").strip()
    try:
        return date.fromisoformat(v).isoformat()
    except ValueError:
        return ""


def sub_view(sub):
    """الحالة الحية تُحسب عند كل قراءة — لا حاجة لمهام مجدولة."""
    if not sub or not sub.get("plan"):
        return {"plan": None, "label": "بلا اشتراك", "status": "none",
                "status_label": "لم تُحدد خطة", "days": None, "price": 0,
                "start_date": "", "end_date": "", "note": ""}
    label = PLANS.get(sub["plan"], (sub["plan"],))[0]
    price = sub.get("price") or 0
    start, end = sub.get("start_date") or "", sub.get("end_date") or ""
    if sub["plan"] == "permanent":
        return {"plan": sub["plan"], "label": label, "status": "active",
                "status_label": "دائم — سارية", "days": None, "price": price,
                "start_date": start, "end_date": "", "note": sub.get("note") or ""}
    days = None
    if end:
        try:
            days = (date.fromisoformat(end) - _today()).days
        except ValueError:
            days = None
    if days is None:
        status, sl = "active", "سارية"
    elif days < 0:
        status, sl = "expired", "منتهية"
    elif days <= 14:
        status, sl = "expiring", "تنتهي قريباً"
    else:
        status, sl = "active", "سارية"
    return {"plan": sub["plan"], "label": label, "status": status,
            "status_label": sl, "days": days, "price": price,
            "start_date": start, "end_date": end, "note": sub.get("note") or ""}


def build_payload(co):
    """حمولة الدفع (خ9): حالة الشركة + صلاحياتها + نسخة اشتراكها — تطبيق
    الشركة ينفّذ الإيقاف/التقييد فعلياً ويعرض تذكير الاشتراك فقط (تذكير
    بوجوب الدفع اليدوي لمزود الخدمة — لا إيقاف تلقائي ولا بوابة دفع)."""
    eff = features_effective(co["id"])
    feats = {k: (v["value"] if v["kind"] == "bool" else int(v["value"]))
             for k, v in eff.items()}
    return {"version": PANEL_VERSION, "pushed_at": _now_iso(),
            "company_status": co.get("status") or "active",
            "features": feats,
            "subscription": {k: co["subscription"][k] for k in
                             ("plan", "label", "status", "status_label", "days",
                              "price", "end_date")}}


# ═══════════════ الدفع الفعلي + الفحص الحي ═══════════════

def _db_push_sync(db_url, key, payload):
    """كتابة مباشرة في قاعدة الشركة (جدول app_settings) — يُنفذ في ThreadPool."""
    if psycopg2 is None:
        raise RuntimeError("مكتبة psycopg2 غير مثبتة.")
    conn = psycopg2.connect(db_url, connect_timeout=10)
    try:
        with conn.cursor() as cur:
            cur.execute("CREATE TABLE IF NOT EXISTS app_settings ("
                        "key TEXT PRIMARY KEY, value TEXT)")
            cur.execute("INSERT INTO app_settings (key, value) VALUES (%s, %s) "
                        "ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value",
                        ("integration_config", json.dumps(payload, ensure_ascii=False)))
            cur.execute("INSERT INTO app_settings (key, value) VALUES (%s, %s) "
                        "ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value",
                        ("app_integration_key", key))
        conn.commit()
        return "كُتبت الإعدادات في app_settings داخل قاعدة الشركة"
    finally:
        conn.close()


def _db_test_sync(db_url):
    if psycopg2 is None:
        raise RuntimeError("مكتبة psycopg2 غير مثبتة.")
    conn = psycopg2.connect(db_url, connect_timeout=10)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
            cur.fetchone()
        return "اتصال القاعدة ناجح (SELECT 1)"
    finally:
        conn.close()


async def push_company(co, ip):
    """دفع الإعدادات: بوابة التكامل HTTP أولاً، وإن فشلت/غابت → قاعدة الشركة.
    النتيجة الحقيقية تُسجل في push_log وaudit_log ولا تُجمَّل أبداً."""
    payload = build_payload(co)
    results, sent = [], False
    loop = asyncio.get_event_loop()
    url = (co.get("service_url") or "").strip()
    if url:
        try:
            async with ClientSession(timeout=ClientTimeout(total=15)) as s:
                async with s.post(url.rstrip("/") + "/api/integration/config",
                                  json=payload,
                                  headers={"X-Integration-Key": co["integration_key"]}) as r:
                    body = (await r.text())[:200]
                    if r.status == 200:
                        sent = True
                        results.append(("http", "قبِلت بوابة الشركة الإعدادات — " + body))
                    else:
                        results.append(("http", "HTTP " + str(r.status) + ": " + _scrub(body)))
        except Exception as e:
            results.append(("http", "تعذر الوصول للخدمة: " + _scrub(str(e)[:160])))
    if not sent and (co.get("db_url") or "").strip():
        try:
            msg = await loop.run_in_executor(
                None, _db_push_sync, co["db_url"].strip(), co["integration_key"], payload)
            sent = True
            results.append(("db", msg))
        except Exception as e:
            results.append(("db", "فشل الدفع المباشر للقاعدة: " + _scrub(str(e)[:160])))
    ok = sent
    method = results[-1][0] if results else "none"
    detail = _scrub(" | ".join(m for _, m in results)) if results \
        else "لا رابط خدمة ولا رابط قاعدة — أضف أحدهما أولاً."
    with _conn() as c:
        c.execute("INSERT INTO push_log (ts, company_id, ok, method, detail) VALUES (?,?,?,?,?)",
                  (_now_iso(), co["id"], 1 if ok else 0, method, detail[:500]))
        c.commit()
    audit("push_ok" if ok else "push_fail", co["id"], detail[:200], ip)
    return {"ok": ok, "method": method, "detail": detail, "payload": payload}


async def test_company(co):
    """فحص حي صادق: الخدمة إن وُجدت والقاعدة إن وُجدت — النتيجة كما هي."""
    loop = asyncio.get_event_loop()
    out = {"service": None, "db": None}
    url = (co.get("service_url") or "").strip()
    if url:
        try:
            async with ClientSession(timeout=ClientTimeout(total=12)) as s:
                async with s.get(url.rstrip("/") + "/health") as r:
                    if r.status < 500:
                        out["service"] = {"ok": True, "detail": "الخدمة تستجيب (HTTP " + str(r.status) + ")"}
                    else:
                        out["service"] = {"ok": False, "detail": "الخدمة تستجيب بخطأ HTTP " + str(r.status)}
        except Exception:
            try:
                async with ClientSession(timeout=ClientTimeout(total=12)) as s:
                    async with s.get(url) as r:
                        out["service"] = {"ok": r.status < 500,
                                          "detail": "الجذر يستجيب (HTTP " + str(r.status) + ") — نقطة /health غير موجودة"}
            except Exception as e:
                out["service"] = {"ok": False, "detail": _scrub("تعذر الوصول: " + str(e)[:140])}
    else:
        out["service"] = {"ok": None, "detail": "لا رابط خدمة محفوظ"}
    dbu = (co.get("db_url") or "").strip()
    if dbu:
        try:
            msg = await loop.run_in_executor(None, _db_test_sync, dbu)
            out["db"] = {"ok": True, "detail": msg}
        except Exception as e:
            out["db"] = {"ok": False, "detail": _scrub("فشل الاتصال: " + str(e)[:140])}
    else:
        out["db"] = {"ok": None, "detail": "لا رابط قاعدة محفوظ (اختياري)"}
    audit("connection_test", co["id"], json.dumps({k: v["ok"] for k, v in out.items()},
                                                  ensure_ascii=False), "")
    return out


def last_push(cid):
    with _conn() as c:
        r = c.execute("SELECT * FROM push_log WHERE company_id=? ORDER BY id DESC LIMIT 1",
                      (cid,)).fetchone()
    return dict(r) if r else None


def audit(action, company_id=None, details="", ip=""):
    # خ4: الكتابة في السجل جهد أفضل — فشلها لا يُسقط الدخول ولا العملية نفسها.
    # خ6: تُكتب في خيط خفي — لا تضيف رحلتَي شبكة إلى زمن كل عملية,
    # والمستخدم لا ينتظر كتابة السجل أبداً.
    def _w():
        try:
            with _conn() as c:
                c.execute("INSERT INTO audit_log (ts, action, company_id, details, ip) VALUES (?,?,?,?,?)",
                          (_now_iso(), str(action)[:60], company_id, str(details)[:500], str(ip)[:64]))
                c.commit()
        except Exception as e:
            log.warning("تعذرت كتابة سجل النشاط (%s): %s", action, _pg_err(e))
    threading.Thread(target=_w, daemon=True, name="audit-writer").start()


def audit_list(limit=60, cid=None):
    with _conn() as c:
        if cid:
            rows = c.execute("SELECT * FROM audit_log WHERE company_id=? ORDER BY id DESC LIMIT ?",
                             (cid, limit)).fetchall()
        else:
            rows = c.execute("SELECT * FROM audit_log ORDER BY id DESC LIMIT ?",
                             (limit,)).fetchall()
    return [dict(r) for r in rows]


def pushes_list(limit=12):
    with _conn() as c:
        rows = c.execute("""SELECT p.*, co.name AS company_name FROM push_log p
                            LEFT JOIN companies co ON co.id = p.company_id
                            ORDER BY p.id DESC LIMIT ?""", (limit,)).fetchall()
    return [dict(r) for r in rows]


def overview():
    cos = companies_list()
    subs = [co["subscription"]["status"] for co in cos]
    return {
        "companies": len(cos),
        "active": sum(1 for s in subs if s == "active"),
        "expiring": sum(1 for s in subs if s == "expiring"),
        "expired": sum(1 for s in subs if s == "expired"),
        "no_sub": sum(1 for s in subs if s == "none"),
        "expiring_list": [
            {"id": co["id"], "name": co["name"],
             "days": co["subscription"]["days"],
             "end_date": co["subscription"]["end_date"]}
            for co in cos if co["subscription"]["status"] == "expiring"],
        "expired_list": [
            {"id": co["id"], "name": co["name"],
             "end_date": co["subscription"]["end_date"]}
            for co in cos if co["subscription"]["status"] == "expired"],
        "recent_pushes": pushes_list(8),
    }


# ═══════════════ نسخة احتياطية JSON (كل جداول اللوحة) ═══════════════

BACKUP_FORMAT = "panel-backup-1"


def backup_dump():
    with _conn() as c:
        d = {
            "format": BACKUP_FORMAT,
            "exported_at": _now_iso(),
            "version": PANEL_VERSION,
            "admin_user": [dict(r) for r in c.execute("SELECT * FROM admin_user").fetchall()],
            "companies": [dict(r) for r in c.execute(
                "SELECT * FROM companies ORDER BY id").fetchall()],
            "company_features": [dict(r) for r in c.execute(
                "SELECT * FROM company_features").fetchall()],
            "subscriptions": [dict(r) for r in c.execute(
                "SELECT * FROM subscriptions").fetchall()],
            "audit_log": [dict(r) for r in c.execute(
                "SELECT * FROM audit_log ORDER BY id DESC LIMIT 500").fetchall()],
            "push_log": [dict(r) for r in c.execute(
                "SELECT * FROM push_log ORDER BY id DESC LIMIT 300").fetchall()],
        }
    d["audit_log"].reverse()
    d["push_log"].reverse()
    return d


def backup_restore(d):
    """يستبدل كل بيانات اللوحة بمحتوى النسخة — يعيد عدد الشركات أو يرفع خطأ.
    ذرية: إما تُكتب كل النسخة أو لا شيء (المعاملة ترجع للخلف عند أي خطأ)."""
    if not isinstance(d, dict) or d.get("format") != BACKUP_FORMAT:
        raise ValueError("الملف ليس نسخة لوحة صالحة (panel-backup-1).")
    cos = d.get("companies")
    if not isinstance(cos, list) or not cos:
        raise ValueError("النسخة بلا قائمة شركات.")
    for co in cos:
        if not isinstance(co, dict) or not str(co.get("name") or "").strip() \
                or not co.get("id"):
            raise ValueError("سطر شركة تالف داخل النسخة (الاسم والمعرّف إلزاميان).")
    feats = [f for f in (d.get("company_features") or []) if isinstance(f, dict)]
    subs = [s for s in (d.get("subscriptions") or []) if isinstance(s, dict)]
    audits = [a for a in (d.get("audit_log") or []) if isinstance(a, dict)][-500:]
    pushes = [p for p in (d.get("push_log") or []) if isinstance(p, dict)][-300:]
    admin = (d.get("admin_user") or [])[:1]
    with _conn() as c:
        # خ7: المالك الحالي لا يُسحب من النسخة — استعادة نسخة قديمة لم تعد
        # تغيّر كلمة مرور المالك بصمت. حساب المالك يُستورد من النسخة فقط
        # إذا كانت اللوحة الحالية بلا مالك (إقلاع جديد / قاعدة جديدة).
        have_owner = c.execute("SELECT 1 FROM admin_user WHERE id=1").fetchone() is not None
        restore_admin = (not have_owner and admin and admin[0].get("username")
                         and admin[0].get("pw_salt") and admin[0].get("pw_hash"))
        for t in ("push_log", "audit_log", "subscriptions", "company_features", "companies"):
            c.execute("DELETE FROM " + t)
        if not have_owner:
            c.execute("DELETE FROM admin_user")
            if restore_admin:
                a = admin[0]
                c.execute("INSERT INTO admin_user (id, username, pw_salt, pw_hash, iterations, "
                          "created_at) VALUES (?, ?, ?, ?, ?, ?)",
                          (1, str(a["username"])[:40], str(a.get("pw_salt") or ""),
                           str(a.get("pw_hash") or ""),
                           int(a.get("iterations") or PBKDF2_ITERS),
                           str(a.get("created_at") or _now_iso())))
        for co in cos:
            c.execute("INSERT INTO companies (id, name, contact, service_url, db_url, "
                      "integration_key, status, notes, created_at) "
                      "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                      (int(co["id"]), str(co["name"])[:80],
                       str(co.get("contact") or "")[:120],
                       str(co.get("service_url") or ""), str(co.get("db_url") or ""),
                       str(co.get("integration_key") or ""),
                       "paused" if co.get("status") == "paused" else "active",
                       str(co.get("notes") or "")[:300],
                       str(co.get("created_at") or _now_iso())))
        for f in feats:
            c.execute("INSERT INTO company_features (company_id, key, value) VALUES (?, ?, ?) "
                      "ON CONFLICT (company_id, key) DO UPDATE SET value=excluded.value",
                      (int(f.get("company_id") or 0), str(f.get("key") or "")[:60],
                       str(f.get("value") or "")))
        for s in subs:
            c.execute("INSERT INTO subscriptions (company_id, plan, price, start_date, "
                      "end_date, note, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?) "
                      "ON CONFLICT (company_id) DO UPDATE SET plan=excluded.plan, "
                      "price=excluded.price, start_date=excluded.start_date, "
                      "end_date=excluded.end_date, note=excluded.note, "
                      "updated_at=excluded.updated_at",
                      (int(s.get("company_id") or 0), str(s.get("plan") or "trial"),
                       float(s.get("price") or 0), str(s.get("start_date") or ""),
                       str(s.get("end_date") or ""), str(s.get("note") or "")[:200],
                       str(s.get("updated_at") or _now_iso())))
        for a in audits:
            c.execute("INSERT INTO audit_log (ts, action, company_id, details, ip) "
                      "VALUES (?, ?, ?, ?, ?)",
                      (str(a.get("ts") or _now_iso()), str(a.get("action") or "")[:60],
                       a.get("company_id"), str(a.get("details") or "")[:500],
                       str(a.get("ip") or "")[:64]))
        for p in pushes:
            c.execute("INSERT INTO push_log (ts, company_id, ok, method, detail) "
                      "VALUES (?, ?, ?, ?, ?)",
                      (str(p.get("ts") or _now_iso()), p.get("company_id"),
                       1 if p.get("ok") else 0, str(p.get("method") or "")[:20],
                       str(p.get("detail") or "")[:500]))
        if USE_PG:
            # الإدخال بمعرّفات صريحة — يجب إعادة ضبط العدّاد التسلسلي بعدها
            for t in ("companies", "audit_log", "push_log"):
                c.execute("SELECT setval(pg_get_serial_sequence(%s, 'id'), "
                          "COALESCE((SELECT MAX(id) FROM " + t + "), 1))", (t,))
        c.commit()
    return len(cos), have_owner   # خ7: العدد + هل حُفظ على مالك اللوحة الحالي


# ═══════════════ الجلسة والوسيط ═══════════════

def _cookie_opts(request):
    proto = request.headers.get("X-Forwarded-Proto", "")
    return {"httponly": True, "samesite": "Lax", "secure": proto == "https",
            "max_age": SESSION_DAYS * 86400, "path": "/"}


# خ6: اسم المالك لا يتغير إلا عند التأسيس — ذاكرة 60 ثانية تكفي
_admin_cache = {"name": None, "at": 0.0}


def current_user(request):
    if session_valid(request.cookies.get("panel_session", "")):
        now = time.time()
        if _admin_cache["name"] and (now - _admin_cache["at"]) < 60.0:
            return _admin_cache["name"]
        with _conn() as c:
            r = c.execute("SELECT username FROM admin_user WHERE id=1").fetchone()
        nm = r["username"] if r else None
        if nm:
            _admin_cache["name"] = nm
            _admin_cache["at"] = now
        return nm
    return None


@web.middleware
async def gzip_mw(request, handler):
    """خ6: ضغط gzip للاستجابات النصية الكبيرة — صفحة اللوحة وردود JSON
    تعود أصغر 4-6 مرات على الاتصالات البطيئة."""
    resp = await handler(request)
    try:
        if "gzip" in request.headers.get("Accept-Encoding", "") and \
                isinstance(resp, web.Response) and resp.body and \
                not resp.headers.get("Content-Encoding"):
            ct = (resp.content_type or "").lower()
            if ct in ("text/html", "application/json", "text/plain") and \
                    (resp.content_length or len(resp.body)) > 1024:
                resp.body = gzip.compress(bytes(resp.body), 6)
                resp.headers["Content-Encoding"] = "gzip"
                resp.content_length = len(resp.body)
    except Exception:
        pass
    return resp


@web.middleware
async def db_err_mw(request, handler):
    """خ4: أي عطل غير متوقع يعود JSON مقروءاً بالعربية بدل صفحة 500 صامتة —
    صفحة الدخول تعرض النص مباشرة فيعرف المالك السبب الحقيقي فوراً،
   ‏والتفصيل الكامل يبقى في سجل الخدمة."""
    try:
        return await handler(request)
    except web.HTTPException:
        raise
    except asyncio.CancelledError:
        raise
    except Exception as e:
        log.exception("عطل في %s %s", request.method, request.path)
        short = _scrub(str(e) or type(e).__name__)   # خ7: لا روابط قاعدة في الواجهة
        status = 503 if isinstance(e, RuntimeError) else 500
        if "/api/" in request.path:
            return jr({"ok": False, "error": "عطل من الخادم: " + short,
                       "db": dict(_db_status)}, status)
        return web.Response(text="عطل من الخادم: " + short,
                            status=status, content_type="text/plain", charset="utf-8")


@web.middleware
async def auth_mw(request, handler):
    if request.path == "/companies":            # نهاية بلا شرطة مائلة
        raise web.HTTPFound("/companies/")
    path = request.path
    # اللوحة تعمل على الجذر وتحت البادئة /companies — طبع البادئة قبل كل الفحوصات
    if path.startswith("/companies"):
        path = path[len("/companies"):] or "/"
    if len(path) > 1 and path.endswith("/"):    # خ3: توحيد الشرطة المائلة النهائية
        path = path.rstrip("/") or "/"
    public = path in ("/login", "/setup", "/health") or \
             path.startswith("/api/login") or path.startswith("/api/setup")
    if public:
        return await handler(request)
    user = current_user(request)
    if user is None:
        if path.startswith("/api/"):
            return web.json_response({"ok": False, "error": "الجلسة منتهية — سجّل الدخول من جديد."},
                                     status=401)
        raise web.HTTPFound("login")
    request["user"] = user
    if request.method == "POST" and \
            request.headers.get("X-Requested-With") != "fetch":
        if path.startswith("/api/"):
            return web.json_response({"ok": False, "error": "طلب مرفوض — رأس الأمان مفقود."},
                                     status=403)
    return await handler(request)


def _json_default(o):
    """خ10: تسلسل JSON آمن — القيم التي لا يعرفها json.dumps تتحول نصاً.
    الجذر المُثبت (لقطة المالك 2026-12-01): قاعدة اللوحة الحية (Neon) أُنشئت
    بنسخة لوحة أقدم فأعمدة توقيتها TIMESTAMPTZ/TIMESTAMP، وCREATE TABLE IF
    NOT EXISTS لا يصحح الأنواع وترحيل خ9 يضيف الأعمدة الناقصة فقط — قراءة
    RealDictCursor تعيد datetime وjson.dumps في jr كان بلا default فسقطت
    تفاصيل الشركة بـ«عطل من الخادم: Object of type datetime is not JSON
    serializable» وكان تنزيل النسخة الاحتياطية سيسقط كذلك. الآن: كل ما فيه
    isoformat() (datetime/date/time) يُسلسل ISO، البايتات تُفك UTF-8 بلا
    انفجار، وما عدا ذلك (Decimal/UUID/timedelta…) str() — لا استجابة JSON
    تسقط على نوع غير متوقع من أي مخطط قاعدة بعد اليوم."""
    try:
        return o.isoformat()
    except Exception:
        pass
    if isinstance(o, (bytes, bytearray)):
        return bytes(o).decode("utf-8", "replace")
    return str(o)


def jr(data, status=200):
    return web.json_response(data, status=status,
                             dumps=lambda d: json.dumps(d, ensure_ascii=False,
                                                        default=_json_default))


def jerr(msg, status=400):
    return jr({"ok": False, "error": _scrub(msg)}, status)


async def read_json(request):
    try:
        d = await request.json()
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _degraded_guard():
    """خ7: في وضع التدهور (اللوحة قلعت على SQLite مؤقت لأن PANEL_DB_URL لم
    يستجب عند الإقلاع) كل الكتابة معطلة — أي شركة تُضاف الآن تُمسح بأول
    إعادة نشر ولا تُرحَّل تلقائياً. رفض صريح برسالة واضحة بدل ضياع صامت."""
    if _db_status.get("degraded"):
        return jerr("اللوحة تعمل الآن على تخزين مؤقت لأن رابط القاعدة الدائمة "
                    "(PANEL_DB_URL) لم يستجب عند الإقلاع — أي إضافة أو تعديل سيضيع "
                    "عند أول إعادة نشر. صحّح الرابط في Render ← Environment ثم أعد "
                    "النشر، وستعود الكتابة للعمل تلقائياً.", 503)
    return None


def _cid(request):
    try:
        return int(request.match_info.get("cid", ""))
    except (TypeError, ValueError):
        return None


def _client_ip(request):
    """خ7: IP الحقيقي خلف بروكسي Render — request.remote كان يعيد عنوان
    البروكسي نفسه لكل الزوار، فكانت 5 محاولات خاطئة من أي فاحص تقفل دخول
    المالك نفسه. آخر عنوان في X-Forwarded-For هو ما سجّله بروكسي المنصة
    (العميل لا يستطيع تزوير موضته لأن البروكسي يضيف عنوانه في النهاية)."""
    fwd = (request.headers.get("X-Forwarded-For") or "").strip()
    if fwd:
        parts = [p.strip() for p in fwd.split(",") if p.strip()]
        if parts:
            return parts[-1][:64]
    return (request.remote or "")[:64]


# خ7: أي رابط في رسالة خطأ (قد يحوي اسم مستخدم وكلمة مرور قاعدة) يُخفى
# قبل عرضه في الواجهة — الرسائل المؤلفة («يبدأ بـ http:// أو https://»)
# لا يتناها النمط لأن ما بعد // فيها فراغ. (الاسم غير _DSN_RE — ذاك
# لتعبير تحليل روابط القاعدة أعلاه.)
_URL_HIDE_RE = re.compile(r"[a-zA-Z][a-zA-Z0-9+.\-]*://[^\s|\"'<>]+")

def _scrub(s):
    return _URL_HIDE_RE.sub("[رابط-مخفي]", str(s))


# ═══════════════ المسارات ═══════════════

async def h_health(request):
    # خ4: فحص حي يعرض حالة القاعدة نفسها — افتح /health في المتصفح
    # وسترى فوراً هل التخزين سليم أم سبب العطل فيه
    return jr({"ok": True, "version": PANEL_VERSION,
               "storage": _db_status["mode"],
               "db_ok": _db_status["ok"],
               "db_error": _db_status["error"],
               "degraded": _db_status["degraded"],
               "keep_alive": {"on": bool(KEEP_ALIVE_ON and _ka_urls()),
                              "interval_s": KEEP_ALIVE_INTERVAL,
                              "targets": len(_ka_urls())}})


async def h_setup(request):
    if await _run_db(admin_exists):
        raise web.HTTPFound("login")
    return web.Response(body=LOGIN_HTML.replace("__MODE__", "setup").encode("utf-8"),
                        content_type="text/html", charset="utf-8",
                        headers={"Cache-Control": "no-store"})


async def h_api_setup(request):
    if request.headers.get("X-Requested-With") != "fetch":   # خ7: مثل باقي نقاط التعديل
        return jerr("طلب مرفوض — رأس الأمان مفقود.", 403)
    if await _run_db(admin_exists):
        return jerr("المالك موجود أصلاً — افتح /login.", 403)
    d = await read_json(request)
    pw = str(d.get("password") or "")
    if len(pw) < 8:
        return jerr("كلمة المرور قصيرة — 8 أحرف على الأقل.")
    await _run_db(admin_create, str(d.get("username") or "owner").strip()[:40] or "owner", pw)
    audit("setup", None, "أُنشئ حساب المالك", _client_ip(request))
    resp = jr({"ok": True})
    resp.set_cookie("panel_session", session_create(), **_cookie_opts(request))
    return resp


async def h_login(request):
    if not await _run_db(admin_exists):
        raise web.HTTPFound("setup")
    return web.Response(body=LOGIN_HTML.replace("__MODE__", "login").encode("utf-8"),
                        content_type="text/html", charset="utf-8",
                        headers={"Cache-Control": "no-store"})


async def h_api_login(request):
    if request.headers.get("X-Requested-With") != "fetch":   # خ7: حماية التسجيل مثل بقية النقاط
        return jerr("طلب مرفوض — رأس الأمان مفقود.", 403)
    ip = _client_ip(request)
    if _locked(ip):
        return jerr("محاولات كثيرة — انتظر 10 دقائق ثم أعد المحاولة.", 429)
    d = await read_json(request)
    user = await _run_db(admin_verify, str(d.get("password") or ""))
    if not user:
        _fail(ip)
        audit("login_fail", None, "كلمة مرور خاطئة", ip)
        return jerr("كلمة المرور غير صحيحة.", 401)
    _clear(ip)
    audit("login_ok", None, "دخول المالك", ip)
    resp = jr({"ok": True, "username": user})
    resp.set_cookie("panel_session", session_create(), **_cookie_opts(request))
    return resp


async def h_api_logout(request):
    session_destroy(request.cookies.get("panel_session", ""))
    audit("logout", None, "خروج", _client_ip(request))
    resp = jr({"ok": True})
    resp.del_cookie("panel_session", path="/")
    return resp


async def h_api_password(request):
    """خ7: تغيير كلمة مرور المالك من تبويب «الحساب» — يطلب الحالية، وعند
    النجاح يُسقط كل الجلسات المفتوحة في كل المتصفحات ويمنح جلسة جديدة."""
    g = _degraded_guard()
    if g:
        return g
    d = await read_json(request)
    user = await _run_db(admin_verify, str(d.get("current") or ""))
    if not user:
        return jerr("كلمة المرور الحالية غير صحيحة.", 401)
    new = str(d.get("new") or "")
    if len(new) < 8:
        return jerr("كلمة المرور الجديدة قصيرة — 8 أحرف على الأقل.")
    await _run_db(admin_set_password, new)
    await _run_db(sessions_wipe)
    audit("password_change", None, "غُيّرت كلمة مرور المالك — أُسقطت كل الجلسات القديمة",
          _client_ip(request))
    resp = jr({"ok": True})
    resp.set_cookie("panel_session", await _run_db(session_create), **_cookie_opts(request))
    return resp


async def h_api_me(request):
    return jr({"ok": True, "username": request["user"], "version": PANEL_VERSION,
               "storage": _db_status["mode"],
               "db_ok": _db_status["ok"],
               "db_error": _db_status["error"],
               "degraded": _db_status["degraded"]})


async def h_dashboard(request):
    return web.Response(body=DASHBOARD_HTML.encode("utf-8"),
                        content_type="text/html", charset="utf-8",
                        headers={"Cache-Control": "no-store"})


async def _run_db(fn, *a):
    """خ6: تنفيذ عمليات القاعدة المتزامنة في خيط منفصل حتى لا تسدّ حلقة
    الأحداث — طلب ثقيل لم يعد يعطل بقية الطلبات أو نبضة keep-alive."""
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, lambda: fn(*a))


async def h_overview(request):
    return jr({"ok": True, "overview": await _run_db(overview)})


async def h_companies(request):
    cos = await _run_db(companies_list)   # خ6
    return jr({"ok": True, "companies": cos,
               "catalog": {k: v for k, v in FEATURE_CATALOG.items()},
               "plans": {k: v[0] for k, v in PLANS.items()}})


async def h_company_add(request):
    g = _degraded_guard()
    if g:
        return g
    d = await read_json(request)
    co, err = await _run_db(company_create, d)
    if err:
        return jerr(err)
    audit("company_create", co["id"], "أُضيفت شركة: " + co["name"], _client_ip(request))
    return jr({"ok": True, "company": co})


async def h_company_edit(request):
    g = _degraded_guard()
    if g:
        return g
    cid = _cid(request)
    d = await read_json(request)
    co, err = await _run_db(company_edit, cid, d)
    if err:
        return jerr(err)
    audit("company_edit", cid, "تعديل بيانات «" + co["name"] + "»", _client_ip(request))
    return jr({"ok": True, "company": co})


async def h_company_delete(request):
    g = _degraded_guard()
    if g:
        return g
    cid = _cid(request)
    co = await _run_db(company_get, cid)
    if not co:
        return jerr("الشركة غير موجودة.", 404)
    ok, err = await _run_db(company_delete, cid)
    if err:
        return jerr(err)
    audit("company_delete", cid, "حُذفت شركة: " + co["name"], _client_ip(request))
    return jr({"ok": True})


async def h_company_get(request):
    cid = _cid(request)
    d = await _run_db(company_detail, cid)   # خ8: استعلام مجمّع واحد
    if not d:
        return jerr("الشركة غير موجودة.", 404)
    return jr({"ok": True, "company": d["company"], "features": d["features"],
               "subscription": d["company"]["subscription"],
               "audit": d["audit"], "pushes": d["pushes"]})


async def h_key_regen(request):
    g = _degraded_guard()
    if g:
        return g
    cid = _cid(request)
    if not await _run_db(company_get, cid):
        return jerr("الشركة غير موجودة.", 404)
    k = await _run_db(key_regen, cid)
    audit("key_regen", cid, "أُعيد توليد مفتاح التكامل", _client_ip(request))
    return jr({"ok": True, "integration_key": k})


async def h_features_save(request):
    g = _degraded_guard()
    if g:
        return g
    cid = _cid(request)
    d = await read_json(request)
    eff, err = await _run_db(features_save, cid, d)
    if err:
        return jerr(err)
    co = await _run_db(company_get, cid)
    audit("features_save", cid, "حُفظت الصلاحيات (" +
          str(len((d.get("features") or {}))) + " مفتاحاً)", _client_ip(request))
    out = {"ok": True, "features": eff}
    if d.get("push"):
        push = await push_company(await _run_db(company_get, cid), _client_ip(request))
        out["push"] = {"ok": push["ok"], "method": push["method"], "detail": push["detail"]}
    return jr(out)


async def h_subscription_save(request):
    g = _degraded_guard()
    if g:
        return g
    cid = _cid(request)
    d = await read_json(request)
    sub, err = await _run_db(sub_save, cid, d)
    if err:
        return jerr(err)
    audit("subscription_save", cid, "اشتراك «" + sub["label"] + "» — " + sub["status_label"],
          _client_ip(request))
    out = {"ok": True, "subscription": sub}
    if d.get("push"):
        push = await push_company(await _run_db(company_get, cid), _client_ip(request))
        out["push"] = {"ok": push["ok"], "method": push["method"], "detail": push["detail"]}
    return jr(out)


async def h_push(request):
    g = _degraded_guard()
    if g:
        return g
    cid = _cid(request)
    co = await _run_db(company_get, cid)
    if not co:
        return jerr("الشركة غير موجودة.", 404)
    push = await push_company(co, _client_ip(request))
    return jr({"ok": True, "push": {"ok": push["ok"], "method": push["method"],
                                    "detail": push["detail"]}})


async def h_test(request):
    g = _degraded_guard()
    if g:
        return g
    cid = _cid(request)
    co = await _run_db(company_get, cid)
    if not co:
        return jerr("الشركة غير موجودة.", 404)
    return jr({"ok": True, "result": await test_company(co)})


async def h_audit(request):
    return jr({"ok": True, "audit": await _run_db(audit_list, 80)})


async def h_backup(request):
    g = _degraded_guard()
    if g:
        return g
    d = await _run_db(backup_dump)
    fname = "panel_backup_" + _now_iso().replace(":", "").replace("-", "") + ".json"
    return web.Response(body=json.dumps(d, ensure_ascii=False, indent=1,
                        default=_json_default).encode("utf-8"),
                        content_type="application/json", charset="utf-8",
                        headers={"Content-Disposition": 'attachment; filename="' + fname + '"',
                                 "Cache-Control": "no-store"})


async def h_restore(request):
    g = _degraded_guard()
    if g:
        return g
    d = await read_json(request)
    try:
        n, owner_kept = await _run_db(backup_restore, d)
    except ValueError as e:
        return jerr(str(e), 400)
    except Exception as e:
        return jerr("فشل الاستعادة — الملف غير متوافق: " + str(e)[:160], 400)
    audit("restore", None, "استُعيدت نسخة احتياطية — " + str(n) + " شركة"
          + (" (كلمة مرور المالك الحالية بقيت كما هي)" if owner_kept else ""),
          _client_ip(request))
    return jr({"ok": True, "companies": n, "owner_kept": owner_kept})


# ═══════════════ خ5: إبقاء الخدمة صاهية keep-alive ═══════════════
# خدمة Render المجانية تنام بعد 15 دقيقة بلا طلبات وأول طلب بعدها
# يستغرق نحو 50 ثانية — النبضة الداخلية كل 10 دقائق إلى الرابط العام
# تمنع النوم تماماً. تنبيه الخطة المجانية: 750 ساعة تشغيل شهرياً لكل
# الحساب — خدمة واحدة صاهية 24/7 تستهلك نحو 730 ساعة، وخدمتان صاهيتان
# معاً يتجاوزان الحد.
KEEP_ALIVE_ON = os.environ.get("KEEP_ALIVE", "1").strip().lower() \
    not in ("0", "false", "no")
KEEP_ALIVE_URLS = [u.strip() for u in
                   (os.environ.get("KEEP_ALIVE_URLS", "") or "").split(",")
                   if u.strip().startswith("http")]
try:
    KEEP_ALIVE_INTERVAL = int(os.environ.get("KEEP_ALIVE_INTERVAL", "600") or 600)
except ValueError:
    KEEP_ALIVE_INTERVAL = 600
KEEP_ALIVE_INTERVAL = min(1800, max(60, KEEP_ALIVE_INTERVAL))


def _ka_urls():
    urls = list(KEEP_ALIVE_URLS)
    self_url = (os.environ.get("RENDER_EXTERNAL_URL") or "").strip().rstrip("/")
    if self_url:
        urls = [self_url + "/health"] + urls
    return urls


async def _keep_alive_loop(app):
    urls = _ka_urls()
    if not urls:
        log.warning("keep-alive معطل — لا RENDER_EXTERNAL_URL ولا KEEP_ALIVE_URLS: "
                    "الخدمة ستسبت بعد 15 دقيقة بلا استخدام.")
        return
    log.info("keep-alive مفعّل: نبضة كل %d ثانية إلى %d رابط — الخدمة لن تنام.",
             KEEP_ALIVE_INTERVAL, len(urls))
    to = ClientTimeout(total=30)
    async with ClientSession() as sess:
        while True:
            await asyncio.sleep(KEEP_ALIVE_INTERVAL)
            for u in urls:
                try:
                    async with sess.get(u, timeout=to) as r:
                        await r.read()
                    log.info("keep-alive: %s → %d", u, r.status)
                except Exception as e:
                    log.warning("keep-alive: فشلت نبضة %s: %s", u, e)
            # نبضة قاعدة اللوحة نفسها حتى لا يسبت حساب Neon/Supabase
            # (خطته المجانية تعلق الحساب بعد دقائق خمول)
            if USE_PG:
                try:
                    with _conn() as c:
                        c.execute("SELECT 1")
                except Exception as e:
                    log.warning("keep-alive: نبضة القاعدة فشلت: %s", _pg_err(e))


async def _start_keep_alive(app):
    if KEEP_ALIVE_ON:
        app["keep_alive_task"] = asyncio.create_task(_keep_alive_loop(app))


async def _stop_keep_alive(app):
    t = app.get("keep_alive_task")
    if t:
        t.cancel()


def build_app():
    app = web.Application(middlewares=[gzip_mw, db_err_mw, auth_mw],
                          client_max_size=2 * 1024 * 1024)  # خ4: أولاً الأخطاء المقروءة
    app.on_startup.append(_start_keep_alive)
    app.on_cleanup.append(_stop_keep_alive)
    # خ3: كل مسار يُسجَّل مرتين — على الجذر (النشر المستقل على Render) وتحت
    # البادئة /companies (الرابط المستخدم في تطبيق المخزون والدمج داخل بوت
    # الشركة). سابقاً كانت المسارات على الجذر فقط فكان /companies/ يعطي 404.
    def _route(method, path, h):
        app.router.add_route(method, path, h)
        if not path.startswith("/companies"):
            app.router.add_route(method, "/companies" + path, h)
    _route("GET", "/health", h_health)
    _route("GET", "/login", h_login)
    _route("POST", "/api/login", h_api_login)
    _route("GET", "/setup", h_setup)
    _route("POST", "/api/setup", h_api_setup)
    _route("GET", "/", h_dashboard)            # يُسجّل أيضاً /companies/
    _route("GET", "/api/me", h_api_me)
    _route("POST", "/api/logout", h_api_logout)
    _route("POST", "/api/password", h_api_password)
    _route("GET", "/api/overview", h_overview)
    _route("GET", "/api/companies", h_companies)
    _route("POST", "/api/companies", h_company_add)
    _route("GET", "/api/companies/{cid}", h_company_get)
    _route("POST", "/api/companies/{cid}", h_company_edit)
    _route("DELETE", "/api/companies/{cid}", h_company_delete)
    _route("POST", "/api/companies/{cid}/regen-key", h_key_regen)
    _route("POST", "/api/companies/{cid}/features", h_features_save)
    _route("POST", "/api/companies/{cid}/subscription", h_subscription_save)
    _route("POST", "/api/companies/{cid}/push", h_push)
    _route("POST", "/api/companies/{cid}/test", h_test)
    _route("GET", "/api/audit", h_audit)
    _route("GET", "/api/backup", h_backup)
    _route("POST", "/api/restore", h_restore)
    return app


# ═══════════════ الواجهات ═══════════════

LOGIN_HTML = r"""<!doctype html>
<html dir="rtl" lang="ar">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#1b2559">
<title>لوحة تحكم الشركات</title>
<style>
:root { --navy:#1b2559; --bg:#f4f6fa; --card:#fff; --line:#e3e6ec;
        --ink:#1d2433; --mut:#6d7280; --acc:#17603c; --acc2:#2fa36b; --red:#c23b3b; }
* { box-sizing:border-box; margin:0; padding:0; }
body { font-family:system-ui,-apple-system,"Segoe UI",Tahoma,sans-serif;
       background:var(--bg); color:var(--ink); min-height:100vh;
       display:flex; align-items:center; justify-content:center; padding:20px; }
.box { background:var(--card); border:1px solid var(--line); border-radius:18px;
       width:100%; max-width:400px; padding:28px 24px;
       box-shadow:0 8px 30px rgba(27,37,89,.10); }
.logo { width:64px; height:64px; border-radius:18px; background:var(--navy); color:#fff;
        display:flex; align-items:center; justify-content:center; font-size:30px; margin:0 auto 14px; }
h1 { font-size:18px; text-align:center; }
p.sub { font-size:13px; color:var(--mut); text-align:center; margin:6px 0 18px; line-height:1.7; }
label { display:block; font-size:13px; color:var(--mut); margin-bottom:6px; }
input { width:100%; padding:12px 14px; border:1px solid var(--line); border-radius:12px;
        font-size:15px; font-family:inherit; background:var(--bg); }
button { width:100%; margin-top:14px; padding:13px; border:0; border-radius:12px;
         background:var(--navy); color:#fff; font-size:15px; font-weight:800;
         cursor:pointer; font-family:inherit; }
button:disabled { opacity:.6; cursor:default; }
.err { display:none; background:#fdecec; color:var(--red); border:1px solid #f3c4c4;
       border-radius:10px; padding:10px 12px; font-size:13px; margin-top:12px; }
.hint { font-size:11.5px; color:var(--mut); margin-top:14px; line-height:1.8; text-align:center; }
</style>
</head>
<body data-mode="__MODE__">
<div class="box">
  <div class="logo">🎛️</div>
  <h1>لوحة تحكم الشركات</h1>
  <p class="sub" id="sub">إدارة تطبيقات المخزون وصلاحياتها واشتراكاتها</p>
  <label for="pw">كلمة مرور المالك</label>
  <input id="pw" type="password" autocomplete="current-password" placeholder="••••••••">
  <div class="err" id="err"></div>
  <button id="go">دخول اللوحة</button>
  <div class="hint">الجلسة محمية بكوكي موقّع وكلمة مرور مشفرة PBKDF2.
  <br>بعد 5 محاولات فاشلة يُقفل الدخول 10 دقائق.</div>
</div>
<script>
(function(){
"use strict";
var mode = document.body.dataset.mode;
var $ = function(s){ return document.querySelector(s); };
function err(m){ var e=$("#err"); e.style.display = m ? "block" : "none"; e.textContent = m || ""; }
if (mode === "setup") {
  document.querySelector("h1").textContent = "تأسيس اللوحة";
  $("#sub").textContent = "أول تشغيل — أنشئ كلمة مرور المالك (8 أحرف على الأقل)";
  $("#go").textContent = "إنشاء كلمة المرور والدخول";
}
$("#go").addEventListener("click", async function(){
  var b = $("#go"); err("");
  var pw = $("#pw").value;
  if (!pw) { err("اكتب كلمة المرور."); return; }
  b.disabled = true; var old = b.textContent; b.textContent = "…";
  try {
    // خ8: مهلة 30 ثانية — لا دوّامة أبدية إذا كان الخادم أو الشبكة عالقين
    var ctl = ("AbortController" in window) ? new AbortController() : null;
    var tm = ctl ? setTimeout(function(){ ctl.abort(); }, 30000) : null;
    var _pb = (location.pathname.replace(/\/+$/, "").indexOf("/companies") === 0) ? "/companies" : "";
    var res = await fetch(_pb + (mode === "setup" ? "/api/setup" : "/api/login"), {
      method: "POST", credentials: "same-origin",
      headers: { "Content-Type": "application/json", "X-Requested-With": "fetch" },
      body: JSON.stringify({ password: pw }), signal: ctl ? ctl.signal : undefined });
    if (tm) clearTimeout(tm);
    var d = null; try { d = await res.json(); } catch(e) {}
    if (!res.ok) { err((d && d.error) || ("HTTP " + res.status)); return; }
    location.href = _pb + "/";
  } catch(e) {
    err(ctl && ctl.signal && ctl.signal.aborted
      ? "انتهت مهلة الطلب (30 ثانية) — أعد المحاولة"
      : (e.message || "خطأ شبكة"));
  } finally { b.disabled = false; b.textContent = old; }
});
$("#pw").addEventListener("keydown", function(e){ if (e.key === "Enter") $("#go").click(); });
})();
</script>
</body>
</html>
"""

DASHBOARD_HTML = r"""<!doctype html>
<html dir="rtl" lang="ar">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#1b2559">
<title>لوحة تحكم الشركات</title>
<style>
:root { --navy:#1b2559; --navy2:#131a40; --bg:#f4f6fa; --card:#fff; --line:#e3e6ec;
        --ink:#1d2433; --mut:#6d7280; --acc:#17603c; --acc2:#2fa36b;
        --gold:#d9a441; --red:#c23b3b; --blue:#5865f2; }
* { box-sizing:border-box; margin:0; padding:0; }
body { font-family:system-ui,-apple-system,"Segoe UI",Tahoma,sans-serif;
       background:var(--bg); color:var(--ink); }
.shell { display:flex; min-height:100vh; }
/* الشريط الجانبي */
.side { width:236px; flex:0 0 236px; background:var(--navy); color:#fff;
        display:flex; flex-direction:column; padding:18px 14px; position:sticky; top:0;
        height:100vh; }
.brand { display:flex; gap:10px; align-items:center; padding:4px 8px 16px;
         border-bottom:1px solid rgba(255,255,255,.14); }
.brand .ic { font-size:26px; }
.brand b { font-size:15px; display:block; }
.brand small { font-size:10.5px; opacity:.65; display:block; margin-top:2px; }
.side nav { margin-top:14px; display:flex; flex-direction:column; gap:6px; }
.navbtn { text-align:right; background:transparent; border:0; color:#c9cfdb;
          padding:11px 12px; border-radius:11px; font-size:14px; font-weight:700;
          cursor:pointer; font-family:inherit; }
.navbtn:hover { background:rgba(255,255,255,.08); color:#fff; }
.navbtn.on { background:rgba(255,255,255,.14); color:#fff; }
.sidefoot { margin-top:auto; border-top:1px solid rgba(255,255,255,.14);
            padding-top:12px; font-size:12px; display:flex; flex-direction:column; gap:8px; }
.sidefoot .dim { opacity:.55; font-size:10.5px; }
/* المحتوى */
.main { flex:1; padding:22px 24px 60px; min-width:0; }
h2.page { font-size:20px; margin-bottom:4px; }
p.psub { font-size:13px; color:var(--mut); margin-bottom:18px; }
.cards { display:grid; grid-template-columns:repeat(auto-fill,minmax(150px,1fr));
         gap:12px; margin-bottom:18px; }
.stat { background:var(--card); border:1px solid var(--line); border-radius:14px;
        padding:14px 16px; }
.stat b { font-size:26px; display:block; }
.stat span { font-size:12.5px; color:var(--mut); }
.sec { background:var(--card); border:1px solid var(--line); border-radius:14px;
       padding:16px; margin-bottom:16px; }
.sec h3 { font-size:15px; margin-bottom:10px; }
.grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(270px,1fr)); gap:12px; }
.cocard { background:var(--card); border:1px solid var(--line); border-radius:14px;
          padding:14px; cursor:pointer; transition:box-shadow .15s; }
.cocard:hover { box-shadow:0 4px 14px rgba(27,37,89,.12); }
.cocard b { font-size:15px; }
.cocard .sm { font-size:12px; color:var(--mut); margin-top:2px; }
.brow { display:flex; flex-wrap:wrap; gap:6px; margin-top:10px; }
.badge { display:inline-block; padding:3px 10px; border-radius:999px;
         font-size:11.5px; font-weight:800; white-space:nowrap; }
.bg-green { background:#e2f5ea; color:#17603c; }
.bg-amber { background:#fff8e6; color:#7a4c07; }
.bg-red { background:#fdecec; color:#c23b3b; }
.bg-gray { background:#eef0f4; color:#4a5060; }
.bg-blue { background:#ecefff; color:#2b3a8f; }
.bg-gold { background:#fff1e0; color:#8a4d0b; }
.btn { display:inline-block; border:0; border-radius:11px; padding:10px 16px;
       font-size:13.5px; font-weight:800; cursor:pointer; font-family:inherit;
       background:var(--navy); color:#fff; }
.btn.pri { background:var(--acc2); }
.btn.ghost { background:transparent; border:1px solid var(--line); color:var(--ink); }
.btn.danger { background:#fdecec; color:var(--red); border:1px solid #f3c4c4; }
.btn.sm { padding:7px 12px; font-size:12.5px; }
.btn:disabled { opacity:.55; cursor:default; }
.btnrow { display:flex; flex-wrap:wrap; gap:8px; }
.tbl-wrap { overflow-x:auto; }
table { width:100%; border-collapse:collapse; }
th, td { padding:9px 10px; border-bottom:1px solid var(--line); text-align:right;
         font-size:13px; white-space:nowrap; }
th { color:var(--mut); font-size:11.5px; font-weight:800; }
td.wrap { white-space:normal; min-width:200px; }
.in { width:100%; padding:10px 12px; border:1px solid var(--line); border-radius:10px;
      font-size:14px; font-family:inherit; background:#fff; color:var(--ink); }
.in:focus { outline:2px solid rgba(47,163,107,.35); }
label.f { display:block; font-size:12.5px; color:var(--mut); margin:10px 0 6px; }
.frow { display:flex; align-items:center; gap:12px; padding:12px 4px;
        border-bottom:1px solid var(--line); }
.frow:last-of-type { border-bottom:0; }
.ftxt { flex:1; min-width:0; }
.ftxt b { font-size:14px; display:block; }
.ftxt small { font-size:12px; color:var(--mut); display:block; margin-top:2px; line-height:1.6; }
.sw { position:relative; display:inline-block; width:46px; height:26px; flex:0 0 46px; }
.sw input { opacity:0; width:0; height:0; }
.sw i { position:absolute; inset:0; background:#c9cfdb; border-radius:999px;
        transition:.2s; cursor:pointer; }
.sw i:before { content:""; position:absolute; top:3px; right:3px; width:20px; height:20px;
               background:#fff; border-radius:50%; transition:.2s; }
.sw input:checked + i { background:var(--acc2); }
.sw input:checked + i:before { transform:translateX(-20px); }
.lim { width:110px; flex:0 0 110px; }
.tabs { display:flex; gap:4px; border-bottom:2px solid var(--line); margin:14px 0; }
.tabbtn { background:transparent; border:0; font-family:inherit; font-size:13.5px;
          font-weight:800; color:var(--mut); padding:10px 14px; cursor:pointer;
          border-bottom:3px solid transparent; margin-bottom:-2px; }
.tabbtn.on { color:var(--navy); border-bottom-color:var(--navy); }
.note { background:#f6f7f9; border:1px solid var(--line); border-radius:11px;
        padding:10px 12px; font-size:12.5px; color:var(--mut); line-height:1.8; margin-bottom:12px; }
.note b { color:var(--ink); }
.keybox { background:var(--navy2); color:#cfe7d8; border-radius:11px; padding:12px 14px;
          font-size:13px; font-family:monospace; word-break:break-all; margin-top:8px; }
.testline { display:flex; gap:8px; align-items:flex-start; padding:8px 0;
            border-bottom:1px dashed var(--line); font-size:13px; }
.testline:last-child { border-bottom:0; }
.overlay { position:fixed; inset:0; background:rgba(16,20,27,.55); z-index:50;
           display:flex; align-items:center; justify-content:center; padding:16px; }
.overlay[hidden] { display:none; }
.modal { background:var(--card); border-radius:16px; width:100%; max-width:540px;
         max-height:90vh; overflow:auto; padding:18px; }
.modal h3 { margin-bottom:6px; }
.toast { position:fixed; right:50%; transform:translateX(50%); bottom:20px;
         background:var(--navy2); color:#fff; border:1px solid #2e3a7a; font-size:13.5px;
         font-weight:700; padding:11px 18px; border-radius:999px; opacity:0;
         pointer-events:none; transition:opacity .25s; max-width:92vw; z-index:99; }
.toast.show { opacity:1; }
.back { background:transparent; border:0; color:var(--blue); font-family:inherit;
        font-size:13px; font-weight:800; cursor:pointer; padding:0; margin-bottom:10px; }
.pushline { font-size:12.5px; color:var(--mut); margin-top:8px; line-height:1.7; }
.empty { text-align:center; color:var(--mut); font-size:13.5px; padding:26px; }
@media (max-width: 900px) {
  .shell { flex-direction:column; }
  .side { width:100%; flex:none; height:auto; position:static; padding:12px 14px 10px; }
  .brand { border-bottom:0; padding-bottom:8px; }
  .side nav { flex-direction:row; overflow-x:auto; margin-top:4px; }
  .navbtn { white-space:nowrap; padding:9px 13px; }
  .sidefoot { margin-top:10px; flex-direction:row; align-items:center;
              border-top:0; padding-top:0; gap:10px; }
  .main { padding:16px 14px 50px; }
}
</style>
</head>
<body>
<div id="dbwarn" hidden style="background:#c23b3b;color:#fff;padding:10px 16px;
     font-size:13px;font-weight:700;text-align:center;line-height:1.7"></div>
<div class="shell">
  <aside class="side">
    <div class="brand"><span class="ic">🎛️</span>
      <div><b>لوحة تحكم الشركات</b><small>تطبيقات المخزون — الصلاحيات والاشتراكات</small></div>
    </div>
    <nav>
      <button class="navbtn on" data-view="overview">📊 نظرة عامة</button>
      <button class="navbtn" data-view="companies">🏢 الشركات</button>
      <button class="navbtn" data-view="audit">🗒️ سجل النشاط</button>
      <button class="navbtn" data-view="account">👤 الحساب</button>
    </nav>
    <div class="sidefoot">
      <span>👤 <span id="meName">…</span></span>
      <span class="dim" id="ver"></span>
      <button class="btn ghost sm" id="btnLogout" style="color:#cfe7d8;border-color:#3a4780">خروج</button>
    </div>
  </aside>
  <main class="main" id="main"></main>
</div>
<div class="overlay" id="ov" hidden><div class="modal" id="modal"></div></div>
<div class="toast" id="toast"></div>
<script>
(function(){
"use strict";
var S = { cur:null, catalog:{}, plans:{}, tab:"features", keyVisible:false };
var $ = function(s){ return document.querySelector(s); };
function esc(s){ var d=document.createElement("div"); d.textContent=(s==null?"":String(s)); return d.innerHTML; }
function toast(m, ok){
  var t=$("#toast"); t.textContent=m; t.classList.add("show");
  t.style.borderColor = (ok===false) ? "#c23b3b" : "#2e3a7a";
  clearTimeout(t._h);
  t._h = setTimeout(function(){ t.classList.remove("show"); }, 3200);
}
function fmtTs(s){ try { return new Date(s).toLocaleString("ar",{day:"numeric",month:"short",hour:"2-digit",minute:"2-digit"}); } catch(e){ return String(s||""); } }
function _pbase(){ var p = location.pathname.replace(/\/+$/, ""); return p.indexOf("/companies") === 0 ? "/companies" : ""; }
function _papi(path){ return path.indexOf("/api") === 0 ? _pbase() + path : path; }
async function api(path, opt){
  opt = opt || {};
  opt.headers = Object.assign({ "X-Requested-With": "fetch" }, opt.headers || {});
  opt.credentials = "same-origin";
  // خ8: مهلة 35 ثانية — كانت الشاشة تبقى على «جارِ التحميل…» إلى الأبد
  // إذا تعطل الخادم أو الشبكة دون رد صريح.
  var ctl = ("AbortController" in window) ? new AbortController() : null;
  if (ctl) opt.signal = ctl.signal;
  var tm = ctl ? setTimeout(function(){ ctl.abort(); }, 35000) : null;
  var r;
  try { r = await fetch(_papi(path), opt); }
  catch(e) {
    if (tm) clearTimeout(tm);
    throw new Error(ctl && ctl.signal && ctl.signal.aborted
      ? "انتهت مهلة الطلب (35 ثانية) — الخادم أو الشبكة بطيء جداً، أعد المحاولة"
      : "خطأ شبكة — تحقق من الاتصال بالخادم");
  }
  if (tm) clearTimeout(tm);
  if (r.status === 401) { location.href = _pbase() + "/login"; throw new Error("الجلسة منتهية"); }
  var d = null; try { d = await r.json(); } catch(e) {}
  if (!r.ok) throw new Error((d && d.error) || ("HTTP " + r.status));
  return d;
}
var ACTION = { company_create:"إضافة شركة", company_edit:"تعديل شركة",
  company_delete:"حذف شركة", features_save:"حفظ الصلاحيات",
  subscription_save:"حفظ الاشتراك", push_ok:"دفع ناجح", push_fail:"فشل دفع",
  connection_test:"فحص اتصال", key_regen:"إعادة توليد المفتاح",
  login_ok:"دخول المالك", login_fail:"محاولة دخول فاشلة", logout:"خروج",
  setup:"تأسيس اللوحة", restore:"استعادة نسخة احتياطية",
  password_change:"تغيير كلمة المرور", password_reset:"إعادة تعيين كلمة المرور" };
function actionLabel(a){ return ACTION[a] || a; }
function subBadge(s){
  if (!s || !s.plan) return '<span class="badge bg-gray">بلا اشتراك</span>';
  if (s.status === "active") return '<span class="badge bg-green">' + esc(s.status_label) + '</span>';
  if (s.status === "expiring") return '<span class="badge bg-amber">' + esc(s.status_label + (s.days != null ? " — " + s.days + " يوم" : "")) + '</span>';
  if (s.status === "expired") return '<span class="badge bg-red">منتهية</span>';
  return '<span class="badge bg-gray">بلا اشتراك</span>';
}
function pushBadge(p){
  if (!p) return '<span class="badge bg-gray">لم يُدفع بعد</span>';
  return p.ok ? '<span class="badge bg-green">دفع ناجح ✓</span>'
              : '<span class="badge bg-red">فشل آخر دفع ✗</span>';
}
function armDouble(btn, fn){
  var label = btn.textContent;
  btn.addEventListener("click", function(){
    if (btn._armed) { btn._armed = false; btn.textContent = label; btn.classList.remove("danger"); fn(); return; }
    btn._armed = true; btn.textContent = "متأكد؟ اضغط مجدداً"; btn.classList.add("danger");
    setTimeout(function(){ if (btn._armed) { btn._armed = false; btn.textContent = label; btn.classList.remove("danger"); } }, 4000);
  });
}
function daysText(days){
  if (days == null) return "بلا تاريخ انتهاء";
  if (days < 0) return "انتهى قبل " + Math.abs(days) + " يوم";
  if (days === 0) return "ينتهي اليوم";
  return "متبقٍ " + days + " يوم";
}

/* ── نظرة عامة ── */
async function loadOverview(){
  var main = $("#main");
  main.innerHTML = '<p class="psub">جارِ التحميل…</p>';
  var d = await api("/api/overview");
  var o = d.overview;
  var h = '<h2 class="page">نظرة عامة</h2><p class="psub">كل تطبيقات الشركات في سطر واحد</p>';
  h += '<div class="cards">'
    + '<div class="stat"><b>' + o.companies + '</b><span>شركات / تطبيقات</span></div>'
    + '<div class="stat"><b style="color:#17603c">' + o.active + '</b><span>اشتراكات سارية</span></div>'
    + '<div class="stat"><b style="color:#8a4d0b">' + o.expiring + '</b><span>تنتهي قريباً</span></div>'
    + '<div class="stat"><b style="color:#c23b3b">' + o.expired + '</b><span>منتهية</span></div>'
    + '<div class="stat"><b style="color:#6d7280">' + (o.no_sub || 0) + '</b><span>بلا اشتراك</span></div>'
    + '</div>';
  if ((o.expiring_list || []).length || (o.expired_list || []).length) {
    h += '<div class="sec"><h3>⏰ تنبيهات الاشتراكات</h3><div class="tbl-wrap"><table><thead><tr><th>الشركة</th><th>الحالة</th><th>الانتهاء</th><th></th></tr></thead><tbody>';
    (o.expired_list || []).forEach(function(x){
      h += '<tr><td><b>' + esc(x.name) + '</b></td><td><span class="badge bg-red">منتهية</span></td><td>' + esc(x.end_date || "—") + '</td><td><button class="btn ghost sm" data-open="' + x.id + '">إدارة</button></td></tr>';
    });
    (o.expiring_list || []).forEach(function(x){
      h += '<tr><td><b>' + esc(x.name) + '</b></td><td><span class="badge bg-amber">' + daysText(x.days) + '</span></td><td>' + esc(x.end_date || "—") + '</td><td><button class="btn ghost sm" data-open="' + x.id + '">إدارة</button></td></tr>';
    });
    h += '</tbody></table></div></div>';
  }
  h += '<div class="sec"><h3>🚀 آخر عمليات الدفع</h3>';
  var ps = o.recent_pushes || [];
  if (!ps.length) { h += '<div class="empty">لا عمليات دفع بعد — افتح شركة واضغط «دفع الإعدادات»</div>'; }
  else {
    h += '<div class="tbl-wrap"><table><thead><tr><th>الشركة</th><th>النتيجة</th><th>القناة</th><th>التفاصيل</th><th>الوقت</th></tr></thead><tbody>';
    ps.forEach(function(p){
      h += '<tr><td><b>' + esc(p.company_name || ("#" + p.company_id)) + '</b></td><td>'
        + (p.ok ? '<span class="badge bg-green">نجح</span>' : '<span class="badge bg-red">فشل</span>')
        + '</td><td>' + esc(p.method) + '</td><td class="wrap">' + esc(p.detail) + '</td><td>' + esc(fmtTs(p.ts)) + '</td></tr>';
    });
    h += '</tbody></table></div>';
  }
  h += '</div>';
  main.innerHTML = h;
  main.querySelectorAll("[data-open]").forEach(function(b){
    b.addEventListener("click", function(){ openCompany(Number(b.dataset.open)); });
  });
}

/* ── الشركات ── */
async function loadCompanies(){
  var main = $("#main");
  main.innerHTML = '<p class="psub">جارِ التحميل…</p>';
  var d = await api("/api/companies");
  S.catalog = d.catalog; S.plans = d.plans;
  var cos = d.companies;
  var h = '<div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:10px">'
    + '<div><h2 class="page">الشركات</h2><p class="psub">كل شركة = تطبيق مخزون خاص بعمالها</p></div>'
    + '<button class="btn pri" id="btnAddCo">＋ إضافة شركة</button></div>';
  if (!cos.length) { h += '<div class="sec empty">لا شركات بعد — أضف أول شركة واربط تطبيقها</div>'; }
  else {
    h += '<div class="grid">';
    cos.forEach(function(c){
      h += '<div class="cocard" data-open="' + c.id + '">'
        + '<b>' + esc(c.name) + '</b>'
        + (c.contact ? '<div class="sm">' + esc(c.contact) + '</div>' : '<div class="sm">بلا بيانات تواصل</div>')
        + '<div class="brow">' + subBadge(c.subscription) + pushBadge(c.last_push)
        + (c.status === "active" ? '<span class="badge bg-blue">نشط</span>' : '<span class="badge bg-gray">موقوف</span>')
        + '</div></div>';
    });
    h += '</div>';
  }
  main.innerHTML = h;
  $("#btnAddCo").addEventListener("click", addCompanyModal);
  main.querySelectorAll("[data-open]").forEach(function(el){
    el.addEventListener("click", function(){ openCompany(Number(el.dataset.open)); });
  });
}

function addCompanyModal(){
  var ov = $("#ov"), m = $("#modal");
  ov.hidden = false;
  m.innerHTML = '<h3>＋ إضافة شركة جديدة</h3>'
    + '<p class="psub">تُنشأ للشركة بطاقة تطبيق + مفتاح تكامل خاص بها فوراً</p>'
    + '<label class="f">اسم الشركة / التطبيق *</label><input class="in" id="mName" maxlength="80">'
    + '<label class="f">تواصل المالك (اسم/هاتف)</label><input class="in" id="mContact" maxlength="120">'
    + '<label class="f">رابط خدمة التطبيق (بعد نشره — يمكن لاحقاً)</label><input class="in" id="mService" placeholder="https://app-company.onrender.com" dir="ltr">'
    + '<label class="f">رابط قاعدة الشركة (اختياري — للدفع المباشر)</label><input class="in" id="mDb" placeholder="postgresql://…" dir="ltr">'
    + '<label class="f">ملاحظة</label><input class="in" id="mNotes" maxlength="300">'
    + '<div class="btnrow" style="margin-top:14px">'
    + '<button class="btn pri" id="mCreate" style="flex:1">إنشاء البطاقة</button>'
    + '<button class="btn ghost" id="mCancel">إلغاء</button></div>';
  $("#mCancel").addEventListener("click", function(){ ov.hidden = true; });
  $("#mCreate").addEventListener("click", async function(){
    var b = $("#mCreate"); b.disabled = true;
    try {
      var d = await api("/api/companies", { method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: $("#mName").value.trim(), contact: $("#mContact").value.trim(),
                               service_url: $("#mService").value.trim(), db_url: $("#mDb").value.trim(),
                               notes: $("#mNotes").value.trim() }) });
      ov.hidden = true;
      toast("أُنشئت البطاقة — انسخ مفتاح التكامل ✅");
      openCompany(d.company.id);
    } catch(e) { toast(e.message, false); }
    finally { b.disabled = false; }
  });
  $("#mName").focus();
}

/* ── تفاصيل شركة ── */
async function openCompany(id){
  var main = $("#main");
  // خ8: تنبيه مبكر أن الانتظار طبيعي على شبكة بطيئة — بدل شاشة صامتة طويلة
  var hintT = setTimeout(function(){
    var p = $("#main .psub");
    if (p) p.textContent = "جارِ التحميل… الشبكة بطيئة أو القاعدة تستجيب ببطء — ما زلنا ننتظر (حتى 35 ثانية ثم رسالة واضحة)";
  }, 8000);
  main.innerHTML = '<p class="psub">جارِ التحميل…</p>';
  try {
    var d = await api("/api/companies/" + id);
    S.cur = d; S.tab = "features"; S.keyVisible = false;
    renderCompany();
  } catch(e) {
    main.innerHTML = '<div class="sec" style="max-width:560px"><h3>⚠️ تعذر فتح تفاصيل الشركة</h3>'
      + '<p class="psub" style="margin-bottom:12px">' + esc(e.message || "خطأ غير معروف") + '</p>'
      + '<div class="btnrow"><button class="btn pri" id="btnRetryCo">🔄 أعد المحاولة</button>'
      + '<button class="btn ghost" id="btnBackCo">← رجوع إلى الشركات</button></div></div>';
    $("#btnRetryCo").addEventListener("click", function(){ openCompany(id); });
    $("#btnBackCo").addEventListener("click", function(){ nav("companies"); });
  } finally { clearTimeout(hintT); }
}
function renderCompany(){
  var c = S.cur.company;
  var main = $("#main");
  var h = '<button class="back" id="btnBack">← رجوع إلى الشركات</button>'
    + '<h2 class="page">' + esc(c.name) + '</h2>'
    + '<div class="brow" style="margin-bottom:14px">' + subBadge(c.subscription) + pushBadge(c.last_push)
    + (c.status === "active" ? '<span class="badge bg-blue">نشط</span>' : '<span class="badge bg-gray">موقوف</span>')
    + '</div>'
    + '<div class="btnrow" style="margin-bottom:16px">'
    + '<button class="btn ghost" id="btnTest">🔌 فحص الاتصال</button>'
    + '<button class="btn" id="btnPush">🚀 دفع الإعدادات الآن</button>'
    + '<button class="btn danger" id="btnDel">🗑 حذف الشركة</button>'
    + '</div>'
    + '<div class="sec" id="testBox" hidden></div>'
    + '<div class="tabs">'
    + '<button class="tabbtn" data-tab="features">🔑 الميزات والصلاحيات</button>'
    + '<button class="tabbtn" data-tab="subscription">💳 الاشتراك</button>'
    + '<button class="tabbtn" data-tab="settings">⚙️ إعدادات الربط</button>'
    + '<button class="tabbtn" data-tab="log">🗒️ سجل الشركة</button>'
    + '</div><div id="tabBox"></div>';
  main.innerHTML = h;
  $("#btnBack").addEventListener("click", function(){ nav("companies"); });   // خ8: أخطاء الشبكة تعالج في nav
  $("#btnTest").addEventListener("click", runTest);
  $("#btnPush").addEventListener("click", runPush);
  armDouble($("#btnDel"), deleteCompany);
  main.querySelectorAll(".tabbtn").forEach(function(b){
    b.addEventListener("click", function(){ S.tab = b.dataset.tab; renderCompany(); });
  });
  renderTab();
}
function renderTab(){
  document.querySelectorAll(".tabbtn").forEach(function(b){
    b.classList.toggle("on", b.dataset.tab === S.tab);
  });
  var box = $("#tabBox");
  if (S.tab === "features") box.innerHTML = tabFeatures();
  else if (S.tab === "subscription") { box.innerHTML = tabSubscription(); wireSubscription(); }
  else if (S.tab === "settings") { box.innerHTML = tabSettings(); wireSettings(); }
  else box.innerHTML = tabLog();
}
function tabFeatures(){
  var f = S.cur.features;
  var h = '<div class="note">📌 ما تضبطه هنا <b>يُدفع فعلياً</b> إلى تطبيق الشركة عبر بوابة التكامل '
    + '(<span dir="ltr">/api/integration/config</span>) أو كتابةً في قاعدة الشركة. '
    + 'التكامل <b>مدمج داخل تطبيق الشركة</b> (الإصدار v218 وما بعده) — لا حاجة لأي ملف إضافي، '
    + 'والدفع يظهر النتيجة الحقيقية: نجح أو فشل ولماذا.</div>';
  Object.keys(f).forEach(function(k){
    var x = f[k];
    var ctrl;
    if (x.kind === "bool") {
      ctrl = '<label class="sw"><input type="checkbox" data-fk="' + k + '"' + (x.value ? " checked" : "") + '><i></i></label>';
    } else {
      ctrl = '<input class="in lim" type="number" min="1" max="1000000" data-fk="' + k + '" value="' + Number(x.value) + '">';
    }
    h += '<div class="frow"><div class="ftxt"><b>' + esc(x.label) + '</b><small>' + esc(x.desc) + (x.kind === "limit" ? " — حد رقمي يفرضه تطبيق الشركة" : "") + '</small></div>' + ctrl + '</div>';
  });
  h += '<div class="btnrow" style="margin-top:16px"><button class="btn pri" id="btnFeatSave">💾 حفظ ودفع إلى التطبيق</button></div>';
  return h;
}
document.addEventListener("click", function(e){
  if (e.target && e.target.id === "btnFeatSave") saveFeatures();
});
async function saveFeatures(){
  var vals = {};
  document.querySelectorAll("[data-fk]").forEach(function(el){
    vals[el.dataset.fk] = (el.type === "checkbox") ? el.checked : Number(el.value);
  });
  var b = $("#btnFeatSave"); b.disabled = true;
  var old = b.textContent; b.textContent = "…يحفظ ويدفع";
  try {
    var d = await api("/api/companies/" + S.cur.company.id + "/features", { method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ features: vals, push: true }) });
    S.cur.features = d.features;
    if (d.push && d.push.ok) toast("حُفظت ودُفعت إلى التطبيق ✅ " + (d.push.method === "db" ? "(كتابة مباشرة)" : ""));
    else toast("حُفظت في اللوحة — لكن الدفع فشل: " + ((d.push && d.push.detail) || "؟"), false);
    renderTab();
  } catch(e) { toast(e.message, false); }
  finally { b.disabled = false; b.textContent = old; }
}
function tabSubscription(){
  var s = S.cur.subscription;
  var plans = S.plans || {};
  var opts = "";
  Object.keys(plans).forEach(function(k){ opts += '<option value="' + k + '"' + (s.plan === k ? " selected" : "") + '>' + esc(plans[k]) + '</option>'; });
  if (!s.plan) opts = '<option value="" selected>— اختر خطة —</option>' + opts;
  var h = '<div class="note">حالة الاشتراك تُحسب <b>حياً</b> عند كل قراءة، وتُدفع نسخة منها مع الإعدادات '
    + 'ليظهر في تطبيق الشركة <b>تذكير فقط</b> بوجوب الدفع قبل انتهاء الصلاحية — '
    + 'الدفع يدوي خارج النظام ولا حواجز دفع إطلاقاً، والإيقاف قرار يدوي من هنا (زر الموقوف في الإعدادات).</div>'
    + '<div style="margin-bottom:12px">' + subBadge(s) + ' <b style="font-size:14px">' + daysText(s.days) + '</b></div>'
    + '<label class="f">الخطة</label><select class="in" id="sPlan">' + opts + '</select>'
    + '<label class="f">السعر (دج — 0 = مجاني)</label><input class="in" id="sPrice" type="number" min="0" step="0.01" value="' + (s.price || 0) + '">'
    + '<label class="f">تاريخ البدء</label><input class="in" id="sStart" type="date" value="' + esc(s.start_date || "") + '">'
    + '<label class="f">تاريخ الانتهاء</label><input class="in" id="sEnd" type="date" value="' + esc(s.end_date || "") + '">'
    + '<div class="btnrow" style="margin-top:10px">'
    + '<button class="btn ghost sm" id="q30">+30 يوم</button>'
    + '<button class="btn ghost sm" id="q365">+365 يوم</button>'
    + '<button class="btn ghost sm" id="qPerm">خطة دائمة</button></div>'
    + '<label class="f">ملاحظة</label><input class="in" id="sNote" maxlength="200" value="' + esc(s.note || "") + '">'
    + '<div class="btnrow" style="margin-top:14px"><button class="btn pri" id="btnSubSave">💾 حفظ ودفع إلى التطبيق</button></div>';
  return h;
}
function wireSubscription(){
  function setEnd(days){
    var t = new Date(); t.setDate(t.getDate() + days);
    $("#sEnd").value = t.toISOString().slice(0, 10);
    if ($("#sStart") && !$("#sStart").value) $("#sStart").value = new Date().toISOString().slice(0, 10);
  }
  $("#q30").addEventListener("click", function(){ $("#sPlan").value = "monthly"; setEnd(30); });
  $("#q365").addEventListener("click", function(){ $("#sPlan").value = "yearly"; setEnd(365); });
  $("#qPerm").addEventListener("click", function(){ $("#sPlan").value = "permanent"; $("#sEnd").value = ""; });
  $("#btnSubSave").addEventListener("click", async function(){
    var b = $("#btnSubSave"); b.disabled = true;
    var old = b.textContent; b.textContent = "…";
    try {
      var d = await api("/api/companies/" + S.cur.company.id + "/subscription", { method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ plan: $("#sPlan").value, price: Number($("#sPrice").value || 0),
                               start_date: $("#sStart").value, end_date: $("#sEnd").value,
                               note: $("#sNote").value.trim(), push: true }) });
      S.cur.subscription = d.subscription;
      S.cur.company.subscription = d.subscription;
      if (d.push && d.push.ok) toast("حُفظ الاشتراك ودُفع إلى التطبيق ✅");
      else toast("حُفظ في اللوحة — الدفع فشل: " + ((d.push && d.push.detail) || "؟"), false);
      renderCompany();
    } catch(e) { toast(e.message, false); }
    finally { b.disabled = false; b.textContent = old; }
  });
}
function tabSettings(){
  var c = S.cur.company;
  var keyShown = S.keyVisible
    ? esc(c.integration_key)
    : '••••••••••••••••' + esc(c.integration_key.slice(-4));
  var h = '<label class="f">اسم الشركة</label><input class="in" id="eName" maxlength="80" value="' + esc(c.name) + '">'
    + '<label class="f">تواصل المالك</label><input class="in" id="eContact" maxlength="120" value="' + esc(c.contact || "") + '">'
    + '<label class="f">رابط خدمة التطبيق</label><input class="in" id="eService" dir="ltr" placeholder="https://…" value="' + esc(c.service_url || "") + '">'
    + '<label class="f">رابط قاعدة الشركة (postgres — للدفع المباشر)</label><input class="in" id="eDb" dir="ltr" placeholder="postgresql://…" value="' + esc(c.db_url || "") + '">'
    + '<label class="f">الحالة</label><select class="in" id="eStatus">'
    + '<option value="active"' + (c.status === "active" ? " selected" : "") + '>نشط</option>'
    + '<option value="paused"' + (c.status === "paused" ? " selected" : "") + '>موقوف</option></select>'
    + '<label class="f">ملاحظة</label><input class="in" id="eNotes" maxlength="300" value="' + esc(c.notes || "") + '">'
    + '<div class="btnrow" style="margin-top:14px"><button class="btn" id="btnCoSave">💾 حفظ البيانات</button></div>'
    + '<h3 style="margin:20px 0 6px">🔐 مفتاح التكامل</h3>'
    + '<p class="psub">يُستخدم في رأس <span dir="ltr">X-Integration-Key</span> لدى بوابة تطبيق الشركة — لا تشاركه.</p>'
    + '<div class="keybox" dir="ltr">' + keyShown + '</div>'
    + '<div class="btnrow" style="margin-top:10px">'
    + '<button class="btn ghost sm" id="btnKeyShow">' + (S.keyVisible ? "إخفاء" : "إظهار") + '</button>'
    + '<button class="btn ghost sm" id="btnKeyCopy">📋 نسخ</button>'
    + '<button class="btn danger sm" id="btnKeyRegen">♻️ إعادة توليد</button></div>'
    + '<p class="pushline">آخر دفع: ' + (c.last_push ? esc(fmtTs(c.last_push.ts)) + " — " + (c.last_push.ok ? "نجح" : "فشل") + " (" + esc(c.last_push.method) + ")" : "لم يُدفع بعد") + '</p>';
  return h;
}
function wireSettings(){
  $("#btnCoSave").addEventListener("click", async function(){
    var b = $("#btnCoSave"); b.disabled = true;
    var old = b.textContent; b.textContent = "…";
    try {
      var d = await api("/api/companies/" + S.cur.company.id, { method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: $("#eName").value.trim(), contact: $("#eContact").value.trim(),
                               service_url: $("#eService").value.trim(), db_url: $("#eDb").value.trim(),
                               status: $("#eStatus").value, notes: $("#eNotes").value.trim() }) });
      S.cur.company = d.company;
      toast("حُفظت بيانات الشركة ✅");
      renderCompany();
    } catch(e) { toast(e.message, false); }
    finally { b.disabled = false; b.textContent = old; }
  });
  $("#btnKeyShow").addEventListener("click", function(){ S.keyVisible = !S.keyVisible; renderTab(); });
  $("#btnKeyCopy").addEventListener("click", async function(){
    try { await navigator.clipboard.writeText(S.cur.company.integration_key); toast("نُسخ المفتاح ✅"); }
    catch(e) { toast("انسخه يدوياً بعد الإظهار", false); }
  });
  armDouble($("#btnKeyRegen"), async function(){
    try {
      var d = await api("/api/companies/" + S.cur.company.id + "/regen-key", { method: "POST" });
      S.cur.company.integration_key = d.integration_key;
      S.keyVisible = true;
      toast("أُعيد توليد المفتاح — حدّث تطبيق الشركة بالمفتاح الجديد ⚠️");
      renderTab();
    } catch(e) { toast(e.message, false); }
  });
}
function tabLog(){
  var rows = S.cur.audit || [];
  var h = '<div class="tbl-wrap"><table><thead><tr><th>الوقت</th><th>الحدث</th><th>التفاصيل</th></tr></thead><tbody>';
  if (!rows.length) h += '<tr><td colspan="3" class="empty">لا أحداث بعد</td></tr>';
  rows.forEach(function(a){
    h += '<tr><td>' + esc(fmtTs(a.ts)) + '</td><td><b>' + esc(actionLabel(a.action)) + '</b></td><td class="wrap">' + esc(a.details) + '</td></tr>';
  });
  h += '</tbody></table></div>';
  return h;
}
async function runTest(){
  var box = $("#testBox");
  box.hidden = false;
  box.innerHTML = '<div class="testline">…يختبر الخدمة والقاعدة…</div>';
  try {
    var d = await api("/api/companies/" + S.cur.company.id + "/test", { method: "POST" });
    var r = d.result;
    var h = '<h3 style="margin-bottom:6px">🔌 نتيجة الفحص الحي</h3>'
      + '<div class="testline"><span>' + (r.service.ok === true ? "✅" : (r.service.ok === false ? "❌" : "⚪")) + '</span><span><b>الخدمة:</b> ' + esc(r.service.detail) + '</span></div>'
      + '<div class="testline"><span>' + (r.db.ok === true ? "✅" : (r.db.ok === false ? "❌" : "⚪")) + '</span><span><b>القاعدة:</b> ' + esc(r.db.detail) + '</span></div>'
      + '<div class="testline"><span>ℹ️</span><span>بوابة التكامل تُختبر فعلياً بزر «دفع الإعدادات الآن» — النتيجة تظهر في سجل الدفع.</span></div>';
    box.innerHTML = h;
  } catch(e) { box.innerHTML = '<div class="testline">❌ ' + esc(e.message) + '</div>'; }
}
async function runPush(){
  var b = $("#btnPush"); b.disabled = true;
  var old = b.textContent; b.textContent = "…يدفع";
  try {
    var d = await api("/api/companies/" + S.cur.company.id + "/push", { method: "POST" });
    if (d.push.ok) toast("دُفعت الإعدادات إلى التطبيق ✅ (" + d.push.method + ")");
    else toast("الدفع فشل: " + d.push.detail, false);
    S.cur.company.last_push = { ok: d.push.ok, ts: new Date().toISOString(), method: d.push.method, detail: d.push.detail };
    renderCompany();
  } catch(e) { toast(e.message, false); }
  finally { b.disabled = false; b.textContent = old; }
}
async function deleteCompany(){
  try {
    await api("/api/companies/" + S.cur.company.id, { method: "DELETE" });
    toast("حُذفت الشركة وسجلها ✅");
    loadCompanies();
  } catch(e) { toast(e.message, false); }
}

/* ── سجل النشاط العام ── */
async function loadAudit(){
  var main = $("#main");
  main.innerHTML = '<p class="psub">جارِ التحميل…</p>';
  var d = await api("/api/audit");
  var h = '<h2 class="page">سجل النشاط</h2><p class="psub">كل ما يحدث في اللوحة — بالترتيب</p><div class="sec">';
  h += '<div class="tbl-wrap"><table><thead><tr><th>الوقت</th><th>الحدث</th><th>الشركة</th><th>التفاصيل</th><th>IP</th></tr></thead><tbody>';
  if (!d.audit.length) h += '<tr><td colspan="5" class="empty">لا أحداث بعد</td></tr>';
  d.audit.forEach(function(a){
    h += '<tr><td>' + esc(fmtTs(a.ts)) + '</td><td><b>' + esc(actionLabel(a.action)) + '</b></td><td>' + (a.company_id ? "#" + a.company_id : "—") + '</td><td class="wrap">' + esc(a.details) + '</td><td dir="ltr">' + esc(a.ip || "—") + '</td></tr>';
  });
  h += '</tbody></table></div></div>'
    + '<div class="sec"><h3>💾 نسخة احتياطية من بيانات اللوحة</h3>'
    + '<div class="note">نزّل نسخة JSON بكل الشركات والصلاحيات والاشتراكات والسجلات واحتفظ بها — '
    + 'تُستعاد في أي وقت أو على أي خادم أو قاعدة جديدة بزر «استعادة». '
    + 'مفيدة عند تغيير قاعدة اللوحة (PANEL_DB_URL) أو قبل أي تعديل كبير.</div>'
    + '<div class="btnrow"><button class="btn" id="btnBkDl">⬇️ تنزيل النسخة الاحتياطية</button>'
    + '<button class="btn ghost" id="btnBkUp">⬆️ استعادة من ملف</button>'
    + '<input type="file" id="bkFile" accept=".json,application/json" style="display:none"></div></div>';
  main.innerHTML = h;
  $("#btnBkDl").addEventListener("click", function(){ location.href = _papi("/api/backup"); });
  $("#btnBkUp").addEventListener("click", function(){ $("#bkFile").click(); });
  $("#bkFile").addEventListener("change", async function(){
    var f = $("#bkFile").files[0];
    if (!f) return;
    if (!confirm("الاستعادة تستبدل كل بيانات اللوحة الحالية بمحتوى الملف — متابعة؟")) return;
    try {
      var txt = await f.text();
      var r = await api("/api/restore", { method: "POST",
        headers: { "Content-Type": "application/json" }, body: txt });
      toast("استُعيدت النسخة — " + r.companies + " شركة ✅"
            + (r.owner_kept ? " — كلمة مرورك الحالية بقيت كما هي" : ""));
      loadAudit();
    } catch(e) { toast(e.message, false); }
  });
}

/* ── حساب المالك (خ7) ── */
function loadAccount(){
  var main = $("#main");
  var h = '<h2 class="page">الحساب والأمان</h2><p class="psub">كلمة مرور المالك — التغيير الناجح يُسقط كل الجلسات المفتوحة فوراً</p>'
    + '<div class="sec" style="max-width:540px">'
    + '<h3>🔑 تغيير كلمة المرور</h3>'
    + '<label class="f">كلمة المرور الحالية</label><input class="in" id="pwCur" type="password" autocomplete="current-password">'
    + '<label class="f">كلمة المرور الجديدة (8 أحرف على الأقل)</label><input class="in" id="pwNew" type="password" autocomplete="new-password">'
    + '<label class="f">تأكيد الجديدة</label><input class="in" id="pwNew2" type="password" autocomplete="new-password">'
    + '<div class="btnrow" style="margin-top:14px"><button class="btn pri" id="btnPwSave">💾 تغيير كلمة المرور</button></div>'
    + '</div>'
    + '<div class="sec" style="max-width:540px"><h3>🚨 نسيان كلمة المرور تماماً؟</h3>'
    + '<div class="note" style="margin-bottom:0">في Render: خدمة اللوحة ← <b>Environment</b> ← أضف '
    + '<span dir="ltr">ADMIN_PASSWORD_RESET=1</span> وتأكد أن <span dir="ltr">ADMIN_PASSWORD</span> '
    + '= الكلمة الجديدة (8+ أحرف) ← <b>Save</b>. يعاد ضبط كلمة المرور عند الإقلاع وتُسقط كل الجلسات '
    + 'القديمة — ثم <b>احذف متغير ADMIN_PASSWORD_RESET</b> بعد الدخول حتى لا يتكرر الضبط في كل تشغيل.</div>'
    + '</div>';
  main.innerHTML = h;
  $("#btnPwSave").addEventListener("click", async function(){
    var b = $("#btnPwSave"); b.disabled = true;
    var old = b.textContent; b.textContent = "…";
    try {
      if (!$("#pwCur").value) throw new Error("اكتب كلمة المرور الحالية.");
      if ($("#pwNew").value !== $("#pwNew2").value) throw new Error("التأكيد لا يطابق كلمة المرور الجديدة.");
      await api("/api/password", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ current: $("#pwCur").value, new: $("#pwNew").value }) });
      toast("غُيّرت كلمة المرور — كل الجلسات الأخرى أُسقطت ✅");
      setTimeout(function(){ location.href = _pbase() + "/login"; }, 1200);
    } catch(e) { toast(e.message, false); }
    finally { b.disabled = false; b.textContent = old; }
  });
}

/* ── التوجيه ── */
function nav(view){
  document.querySelectorAll(".navbtn").forEach(function(b){
    b.classList.toggle("on", b.dataset.view === view);
  });
  if (view === "overview") loadOverview().catch(function(e){ toast(e.message, false); });
  else if (view === "companies") loadCompanies().catch(function(e){ toast(e.message, false); });
  else if (view === "account") loadAccount();
  else loadAudit().catch(function(e){ toast(e.message, false); });
}
document.querySelectorAll(".navbtn").forEach(function(b){
  b.addEventListener("click", function(){ nav(b.dataset.view); });
});
$("#btnLogout").addEventListener("click", async function(){
  try { await api("/api/logout", { method: "POST" }); } catch(e) {}
  location.href = _pbase() + "/login";
});
$("#ov").addEventListener("click", function(e){
  if (e.target === $("#ov")) $("#ov").hidden = true;
});
document.addEventListener("DOMContentLoaded", async function(){
  try {
    var me = await api("/api/me");
    $("#meName").textContent = me.username;
    $("#ver").textContent = me.version;
    if (me.db_ok === false || me.degraded === true) {           // خ4/خ7: شريط تحذير حالة القاعدة أعلى اللوحة
      var w = $("#dbwarn");
      w.hidden = false;
      w.textContent = me.degraded
        ? "⚠️ قاعدة اللوحة غير موصولة — تعمل اللوحة على تخزين مؤقت تُمسح بياناته بأول إعادة نشر، وكل عمليات الإضافة والتعديل والاستعادة معطّلة الآن حمايةً من ضياع البيانات. صحّح PANEL_DB_URL في Render ثم أعد النشر. السبب: "
          + (me.db_error || "غير معروف")
        : "قاعدة اللوحة غير موصولة — البيانات تُمسح بالنشر حتى يُصلح PANEL_DB_URL. السبب: "
          + (me.db_error || "غير معروف");
    }
    nav("overview");
  } catch(e) { toast(e.message, false); }
});
})();
</script>
</body>
</html>
"""


def main():
    print("═══ لوحة تحكم الشركات — " + PANEL_VERSION + " ═══")
    if USE_PG:
        print("التخزين: Postgres خارجي دائم (PANEL_DB_URL) — البيانات لا تُمسح بالنشر أو السبات.")
    else:
        print("التخزين: SQLite محلي:", DB_PATH)
        if os.environ.get("RENDER"):
            log.warning("⚠️ على Render القرص مؤقت: بيانات SQLite تُمسح عند كل نشر أو سبات للخدمة. "
                        "أضف متغير البيئة PANEL_DB_URL (رابط Postgres مجاني مثل Neon أو Supabase) "
                        "ليصبح تخزين اللوحة دائماً — الخطوات في README.md.")
    init_db()
    # خ7: طوارئ نسيان كلمة المرور — ADMIN_PASSWORD_RESET=1 مع ADMIN_PASSWORD
    # الجديدة يعيد ضبط كلمة مرور المالك ويُسقط كل الجلسات عند الإقلاع.
    if ADMIN_RESET_PW:
        if len(ADMIN_PASSWORD_ENV) < 8:
            log.warning("ADMIN_PASSWORD_RESET مفعّل لكن ADMIN_PASSWORD أقصر من 8 أحرف — تم التجاهل.")
        elif admin_exists():
            admin_set_password(ADMIN_PASSWORD_ENV)
            sessions_wipe()
            audit("password_reset", None, "أُعيدت تعيين كلمة مرور المالك عبر ADMIN_PASSWORD_RESET", "")
            log.warning("خ7: أُعيدت تعيين كلمة مرور المالك (ADMIN_PASSWORD_RESET=1) — "
                        "أُسقطت كل الجلسات القديمة. احذف متغير ADMIN_PASSWORD_RESET بعد الدخول.")
        else:
            admin_create("owner", ADMIN_PASSWORD_ENV)
            log.info("أُنشئ المالك من ADMIN_PASSWORD (مع ADMIN_PASSWORD_RESET).")
    print("فحص القاعدة عند الإقلاع:", "سليم" if _db_status.get("ok")
          else "⚠️ " + str(_db_status.get("error") or "غير معروفة"))
    print("الوضع الأول:", "setup" if not admin_exists() else "login")
    app = build_app()
    print("الخادم يستمع على المنفذ:", PORT)
    web.run_app(app, host="0.0.0.0", port=PORT, print=lambda *a: None)


if __name__ == "__main__":
    main()
