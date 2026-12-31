import os
import json
import sqlite3
import random
from datetime import datetime
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

app = FastAPI(title="YOUTH AI AGENT OS - Refolda Agency")
DB_PATH = "agency.db"

LANG_NAMES = {
    "ar": "العربية",
    "en": "English",
    "ku": "کوردی (Sorani Kurdish)",
    "fr": "Français",
    "tr": "Türkçe"
}


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS youth (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            skill_level TEXT DEFAULT 'قيد التقييم',
            verified_skills TEXT DEFAULT '[]',
            recommended_track TEXT DEFAULT '',
            recommended_courses TEXT DEFAULT '[]',
            enrolled_courses TEXT DEFAULT '[]',
            confidence_score INTEGER DEFAULT 0,
            passport_summary TEXT DEFAULT '',
            created_at TEXT
        )
    """)

    for col_sql in [
        "ALTER TABLE youth ADD COLUMN recommended_courses TEXT DEFAULT '[]'",
        "ALTER TABLE youth ADD COLUMN enrolled_courses TEXT DEFAULT '[]'"
    ]:
        try:
            c.execute(col_sql)
        except Exception:
            pass

    c.execute("""
        CREATE TABLE IF NOT EXISTS company_codes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT NOT NULL,
            access_code TEXT UNIQUE NOT NULL,
            created_at TEXT
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            trainer_email TEXT NOT NULL,
            price TEXT NOT NULL,
            resource_url TEXT DEFAULT '',
            students_count INTEGER DEFAULT 0,
            status TEXT DEFAULT 'pending_admin',
            created_at TEXT
        )
    """)

    try:
        c.execute("ALTER TABLE courses ADD COLUMN resource_url TEXT DEFAULT ''")
    except Exception:
        pass

    c.execute("""
        CREATE TABLE IF NOT EXISTS deals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT NOT NULL,
            request_type TEXT NOT NULL,
            problem_description TEXT NOT NULL,
            ai_diagnosis TEXT,
            solution_type TEXT,
            matched_candidates TEXT DEFAULT '[]',
            time_saved_minutes INTEGER DEFAULT 0,
            cost_reduction_percent INTEGER DEFAULT 0,
            confidence_score INTEGER DEFAULT 92,
            proposed_price TEXT DEFAULT '$450',
            admin_notes TEXT DEFAULT '',
            client_feedback TEXT DEFAULT '',
            status TEXT DEFAULT 'pending_admin',
            created_at TEXT
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS agency_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            event_time TEXT NOT NULL,
            link_url TEXT DEFAULT '',
            created_at TEXT
        )
    """)

    c.execute("SELECT COUNT(*) FROM youth")
    if c.fetchone()[0] == 0:
        sample_youth = [
            ("علي حسين جاسم", "ali.hussein@iq-talent.com", "متوسط - جاهز للعمل الإداري",
             '["Excel المتقدم", "Word", "إدارة المبيعات والكاشير"]', "مسار المحاسبة والإدارة الرقمية",
             '["أساسيات Excel و Word للعمل الفوري"]', '["أساسيات Excel و Word للعمل الفوري"]', 94,
             "مؤهل للعمل الفوري في الشركات والمحلات التجارية في إدارة المبيعات والحسابات اليومية وتنظيم المخازن باستخدام Excel و Word باحترافية.", datetime.now().isoformat()),
            ("زهراء محمد كريم", "zahraa.ai@iq-talent.com", "متقدم - ذكاء اصطناعي وبيانات",
             '["Python", "SQL", "تحليل البيانات", "أتمتة العمليات"]', "شهادة Microsoft Azure AI & Data",
             '["بناء وكلاء الذكاء الاصطناعي وأتمتة الأعمال"]', '["بناء وكلاء الذكاء الاصطناعي وأتمتة الأعمال"]', 97,
             "مطورة حلول بيانات وأتمتة متقدمة، قادرة على بناء أنظمة تحليل البيانات ولوحات المتابعة الذكية للمصانع والشركات.", datetime.now().isoformat()),
            ("مصطفى علاء الدين", "mustafa.sec@iq-talent.com", "متقدم - أمن سيبراني وشبكات",
             '["Cisco CCNA", "CompTIA Security+", "حماية الأنظمة"]', "مسار الأمن السيبراني المؤسسي (ISC2)",
             '["أساسيات الأمن السيبراني وحماية البيانات"]', '[]', 95,
             "مختص أمن معلومات وشبكات معتمد، مؤهل لتأمين البنية التحتية الرقمية وحماية بيانات المؤسسات.", datetime.now().isoformat()),
            ("نور الهدى صباح", "noor.office@iq-talent.com", "مبتدئ مؤهل - دعم وعمليات",
             '["Excel الأساسي", "Word", "خدمة العملاء"]', "تطوير مهارات الإدارة والتسويق الرقمي",
             '["أساسيات Excel و Word للعمل الفوري"]', '[]', 91,
             "مؤهلة للعمل الفوري في المكاتب والمحلات التجارية في استقبال العملاء وتنظيم الملفات الإدارية.", datetime.now().isoformat())
        ]
        c.executemany("""
            INSERT INTO youth (name, email, skill_level, verified_skills, recommended_track, recommended_courses, enrolled_courses, confidence_score, passport_summary, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, sample_youth)

    c.execute("SELECT COUNT(*) FROM company_codes")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO company_codes (company_name, access_code, created_at) VALUES (?, ?, ?)",
                  ("شركة النخيل للتجارة والصناعة", "DXB-2026", datetime.now().isoformat()))

    c.execute("SELECT COUNT(*) FROM courses")
    if c.fetchone()[0] == 0:
        sample_courses = [
            ("أساسيات Excel و Word للعمل الفوري في الشركات والمحلات", "تأهيل إداري", "trainer.ahmed@academy.iq", "مجاني", "https://youtube.com/@iq-office-academy", 18, "approved", datetime.now().isoformat()),
            ("بناء وكلاء الذكاء الاصطناعي وأتمتة الأعمال (AI Agents)", "أتمتة وذكاء اصطناعي", "sara.tech@academy.iq", "$45", "https://youtube.com/@sara-ai-agents", 12, "approved", datetime.now().isoformat()),
            ("أساسيات الأمن السيبراني وحماية البيانات (CompTIA)", "أمن سيبراني", "omar.sec@academy.iq", "$60", "https://youtube.com/@omar-cybersec", 9, "approved", datetime.now().isoformat())
        ]
        c.executemany("""
            INSERT INTO courses (title, category, trainer_email, price, resource_url, students_count, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, sample_courses)

    c.execute("SELECT COUNT(*) FROM agency_events")
    if c.fetchone()[0] == 0:
        sample_events = [
            ("مسابقة غرفة دبي العالمية للذكاء الاصطناعي (Create AI Agents Championship)", "الذكاء الاصطناعي والتقنية", "التقديم مفتوح الآن — النهائيات في دبي", "https://www.dubaichamberdigital.com", datetime.now().isoformat()),
            ("مؤتمر البث المباشر: مستقبل الأتمتة وفرص العمل للشباب في العراق", "تقنية وريادة أعمال", "يبدأ البث المباشر بعد ساعة واحدة", "https://meet.google.com/live-youth-ai", datetime.now().isoformat()),
            ("ورشة التأهيل السريع للمحاسبة الرقمية وإدارة المبيعات", "تأهيل إداري ومحاسبة", "غداً الساعة 6:00 مساءً أونلاين", "https://youtube.com/live", datetime.now().isoformat())
        ]
        c.executemany("""
            INSERT INTO agency_events (title, category, event_time, link_url, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, sample_events)

    conn.commit()
    conn.close()


init_db()


def get_api_key() -> Optional[str]:
    conn = get_db()
    row = conn.execute("SELECT value FROM settings WHERE key = 'GEMINI_API_KEY'").fetchone()
    conn.close()
    if row and row["value"]:
        return row["value"].strip()
    env_key = os.getenv("GEMINI_API_KEY", "").strip()
    return env_key if env_key else None


def get_gemini_client():
    api_key = get_api_key()
    if not api_key:
        raise HTTPException(
            status_code=400,
            detail="مفتاح GEMINI_API_KEY غير مضبوط. يرجى إضافته من بوابة إدارة الوكالة."
        )
    return genai.Client(api_key=api_key)


class ApiKeyPayload(BaseModel):
    api_key: str


class YouthRegisterPayload(BaseModel):
    name: str
    email: str


class YouthAssessPayload(BaseModel):
    email: str
    current_skills: str
    target_goal: str
    lang: Optional[str] = "ar"


class YouthEnrollPayload(BaseModel):
    email: str
    course_title: str


class LiveFeedPayload(BaseModel):
    interest: str
    lang: Optional[str] = "ar"


class CompanyLoginPayload(BaseModel):
    company_name: str
    access_code: str


class CompanyProblemPayload(BaseModel):
    company_name: str
    request_type: str
    description: str
    lang: Optional[str] = "ar"


class DealClientActionPayload(BaseModel):
    deal_id: int
    action: str
    feedback: Optional[str] = ""


class CourseCreatePayload(BaseModel):
    title: str
    category: str
    custom_category: Optional[str] = ""
    trainer_email: str
    price: str
    resource_url: Optional[str] = ""


class AdminCodePayload(BaseModel):
    company_name: str


class AdminDealApprovePayload(BaseModel):
    deal_id: int
    final_price: str
    admin_notes: str
    decision: str


class AdminCourseApprovePayload(BaseModel):
    course_id: int
    decision: str


class AdminEventPayload(BaseModel):
    title: str
    category: str
    event_time: str
    link_url: str


class ReportPayload(BaseModel):
    lang: Optional[str] = "ar"


@app.get("/", response_class=HTMLResponse)
async def home():
    with open("templates/index.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())


@app.get("/api/state")
async def get_state():
    conn = get_db()
    youth_rows = [dict(r) for r in conn.execute("SELECT * FROM youth ORDER BY id DESC").fetchall()]
    for y in youth_rows:
        y["verified_skills"] = json.loads(y["verified_skills"] or "[]")
        y["recommended_courses"] = json.loads(y["recommended_courses"] or "[]")
        y["enrolled_courses"] = json.loads(y["enrolled_courses"] or "[]")

    courses_rows = [dict(r) for r in conn.execute("SELECT * FROM courses ORDER BY id DESC").fetchall()]
    codes_rows = [dict(r) for r in conn.execute("SELECT * FROM company_codes ORDER BY id DESC").fetchall()]
    deals_rows = [dict(r) for r in conn.execute("SELECT * FROM deals ORDER BY id DESC").fetchall()]
    events_rows = [dict(r) for r in conn.execute("SELECT * FROM agency_events ORDER BY id DESC").fetchall()]
    for d in deals_rows:
        d["matched_candidates"] = json.loads(d["matched_candidates"] or "[]")

    conn.close()
    return {
        "has_api_key": bool(get_api_key()),
        "youth": youth_rows,
        "courses": courses_rows,
        "company_codes": codes_rows,
        "deals": deals_rows,
        "events": events_rows
    }


@app.post("/api/config/apikey")
async def save_api_key(payload: ApiKeyPayload):
    key = payload.api_key.strip()
    if not key:
        raise HTTPException(status_code=400, detail="يرجى إدخال مفتاح API صالح.")
    conn = get_db()
    conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('GEMINI_API_KEY', ?)", (key,))
    conn.commit()
    conn.close()
    os.environ["GEMINI_API_KEY"] = key
    return {"status": "ok", "message": "تم حفظ وتفعيل مفتاح الذكاء الاصطناعي بنجاح!"}


@app.post("/api/youth/register")
async def youth_register(payload: YouthRegisterPayload):
    conn = get_db()
    existing = conn.execute("SELECT * FROM youth WHERE email = ?", (payload.email.strip(),)).fetchone()
    if existing:
        data = dict(existing)
        data["verified_skills"] = json.loads(data["verified_skills"] or "[]")
        data["recommended_courses"] = json.loads(data["recommended_courses"] or "[]")
        data["enrolled_courses"] = json.loads(data["enrolled_courses"] or "[]")
        conn.close()
        return {"status": "ok", "youth": data}

    conn.execute(
        "INSERT INTO youth (name, email, created_at) VALUES (?, ?, ?)",
        (payload.name.strip(), payload.email.strip(), datetime.now().isoformat())
    )
    conn.commit()
    new_row = dict(conn.execute("SELECT * FROM youth WHERE email = ?", (payload.email.strip(),)).fetchone())
    new_row["verified_skills"] = []
    new_row["recommended_courses"] = []
    new_row["enrolled_courses"] = []
    conn.close()
    return {"status": "ok", "youth": new_row}


@app.post("/api/youth/assess")
async def youth_assess(payload: YouthAssessPayload):
    client = get_gemini_client()
    conn = get_db()
    approved_courses = [dict(r) for r in conn.execute("SELECT title, category, price FROM courses WHERE status = 'approved'").fetchall()]
    target_lang = LANG_NAMES.get(payload.lang or "ar", "العربية")

    prompt = f"""
    You are the Smart Assessment & Training AI Agent in Refolda Agency (YOUTH AI AGENT OS).
    Respond strictly in this language: {target_lang}.
    Analyze the youth profile based on their inputs:
- Current skills: {payload.current_skills}
- Target career goal: {payload.target_goal}
- Available approved courses in the agency: {json.dumps(approved_courses, ensure_ascii=False)}

    Tasks:
1. Determine their accurate professional level (skill_level).
2. Extract 3 to 5 verified skills (verified_skills).
3. Define a recommended training track (recommended_track) and select matching courses from the agency's available courses (recommended_courses).
4. Write a professional CV summary paragraph for companies (passport_summary).
5. Provide a confidence score between 88 and 99 (confidence_score).

    Return ONLY valid JSON with these exact keys:
    {{
      "skill_level": "...",
      "verified_skills": ["...", "..."],
      "recommended_track": "...",
      "recommended_courses": ["...", "..."],
      "passport_summary": "...",
      "confidence_score": 95
    }}
    """
    response = client.models.generate_content(
        model="gemini-3.1-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json")
    )
    result = json.loads(response.text)

    conn.execute("""
        UPDATE youth
        SET skill_level = ?, verified_skills = ?, recommended_track = ?, recommended_courses = ?, passport_summary = ?, confidence_score = ?
        WHERE email = ?
    """, (
        result.get("skill_level", "Qualified"),
        json.dumps(result.get("verified_skills", []), ensure_ascii=False),
        result.get("recommended_track", ""),
        json.dumps(result.get("recommended_courses", []), ensure_ascii=False),
        result.get("passport_summary", ""),
        int(result.get("confidence_score", 94)),
        payload.email.strip()
    ))
    conn.commit()
    updated = dict(conn.execute("SELECT * FROM youth WHERE email = ?", (payload.email.strip(),)).fetchone())
    updated["verified_skills"] = json.loads(updated["verified_skills"] or "[]")
    updated["recommended_courses"] = json.loads(updated["recommended_courses"] or "[]")
    updated["enrolled_courses"] = json.loads(updated["enrolled_courses"] or "[]")
    conn.close()
    return {"status": "ok", "youth": updated}


@app.post("/api/youth/enroll")
async def youth_enroll(payload: YouthEnrollPayload):
    conn = get_db()
    row = conn.execute("SELECT * FROM youth WHERE email = ?", (payload.email.strip(),)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Account not found")
    enrolled = json.loads(row["enrolled_courses"] or "[]")
    if payload.course_title not in enrolled:
        enrolled.append(payload.course_title)
        conn.execute("UPDATE youth SET enrolled_courses = ? WHERE email = ?", (json.dumps(enrolled, ensure_ascii=False), payload.email.strip()))
        conn.execute("UPDATE courses SET students_count = students_count + 1 WHERE title = ?", (payload.course_title,))
        conn.commit()
    updated = dict(conn.execute("SELECT * FROM youth WHERE email = ?", (payload.email.strip(),)).fetchone())
    updated["verified_skills"] = json.loads(updated["verified_skills"] or "[]")
    updated["recommended_courses"] = json.loads(updated["recommended_courses"] or "[]")
    updated["enrolled_courses"] = json.loads(updated["enrolled_courses"] or "[]")
    conn.close()
    return {"status": "ok", "youth": updated}


@app.post("/api/youth/live-feed")
async def youth_live_feed(payload: LiveFeedPayload):
    client = get_gemini_client()
    conn = get_db()
    events = [dict(r) for r in conn.execute("SELECT title, category, event_time, link_url FROM agency_events ORDER BY id DESC").fetchall()]
    conn.close()
    target_lang = LANG_NAMES.get(payload.lang or "ar", "العربية")

    prompt = f"""
    You are the Live Opportunities AI Agent in Refolda Agency (YOUTH AI AGENT OS).
    Respond strictly in this language: {target_lang}.
    The user's interests are: ({payload.interest}).

    First: Review these agency events and conferences:
    {json.dumps(events, ensure_ascii=False)}
    Include the matching ones (and any important agency events) clearly at the top, with their live timing and URL.

    Second: Provide 3 real, active online opportunities matching ({payload.interest}) in Iraq, MENA, and globally (AI competitions, free scholarships, live streams, or hackathons) with links and how to join.

    Format the response cleanly and clearly in {target_lang}.
    """
    try:
        response = client.models.generate_content(
            model="gemini-3.1-flash-lite",
            contents=prompt,
            config=types.GenerateContentConfig(tools=[{"google_search": {}}])
        )
    except Exception:
        response = client.models.generate_content(
            model="gemini-3.1-flash-lite",
            contents=prompt
        )
    return {"status": "ok", "feed_markdown": response.text}


@app.post("/api/company/login")
async def company_login(payload: CompanyLoginPayload):
    conn = get_db()
    row = conn.execute(
        "SELECT * FROM company_codes WHERE TRIM(company_name) = ? AND TRIM(access_code) = ?",
        (payload.company_name.strip(), payload.access_code.strip())
    ).fetchone()
    conn.close()
    if not row:
        raise HTTPException(
            status_code=401,
            detail="خطأ في الدخول: اسم الشركة أو رمز الدخول غير صحيح."
        )
    return {"status": "ok", "company_name": row["company_name"], "access_code": row["access_code"]}


@app.post("/api/company/submit-problem")
async def company_submit_problem(payload: CompanyProblemPayload):
    client = get_gemini_client()
    conn = get_db()
    youth_list = [dict(r) for r in conn.execute("SELECT name, skill_level, verified_skills, passport_summary, confidence_score FROM youth").fetchall()]
    target_lang = LANG_NAMES.get(payload.lang or "ar", "العربية")

    prompt = f"""
    You are the Central AI Workforce & Problem Solver Agent in Refolda Agency (YOUTH AI AGENT OS).
    Respond strictly in this language: {target_lang}.
    Client Organization: {payload.company_name}
    Request Type: {payload.request_type}
    Description: {payload.description}

    Available Verified Youth Talent Pool:
    {json.dumps(youth_list, ensure_ascii=False)}

    Tasks:
1. Diagnose the root operational or technical problem (ai_diagnosis).
2. Define the optimal solution model (solution_type).
3. Match 1 to 3 best candidates from the talent pool with role, match_percent, and reason.
4. Estimate KPIs (time_saved_minutes, cost_reduction_percent, confidence_score).
5. Propose a fair initial price in USD (e.g. "$450").

    Return ONLY valid JSON with these exact keys:
    {{
      "ai_diagnosis": "...",
      "solution_type": "...",
      "matched_candidates": [
        {{"name": "...", "role": "...", "match_percent": 95, "reason": "..."}}
      ],
      "time_saved_minutes": 1200,
      "cost_reduction_percent": 35,
      "confidence_score": 94,
      "proposed_price": "$450"
    }}
    """
    response = client.models.generate_content(
        model="gemini-3.1-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json")
    )
    result = json.loads(response.text)

    conn.execute("""
        INSERT INTO deals (
            company_name, request_type, problem_description, ai_diagnosis, solution_type,
            matched_candidates, time_saved_minutes, cost_reduction_percent, confidence_score,
            proposed_price, status, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending_admin', ?)
    """, (
        payload.company_name,
        payload.request_type,
        payload.description,
        result.get("ai_diagnosis", ""),
        result.get("solution_type", ""),
        json.dumps(result.get("matched_candidates", []), ensure_ascii=False),
        int(result.get("time_saved_minutes", 600)),
        int(result.get("cost_reduction_percent", 30)),
        int(result.get("confidence_score", 92)),
        result.get("proposed_price", "$400"),
        datetime.now().isoformat()
    ))
    conn.commit()
    conn.close()
    return {
        "status": "ok",
        "analysis": result
    }


@app.post("/api/company/deal-action")
async def company_deal_action(payload: DealClientActionPayload):
    conn = get_db()
    status_map = {
        "accept_pay": "accepted_paid",
        "modify": "revision_requested",
        "reject": "rejected"
    }
    new_status = status_map.get(payload.action, "approved_for_company")
    conn.execute(
        "UPDATE deals SET status = ?, client_feedback = ? WHERE id = ?",
        (new_status, payload.feedback or "", payload.deal_id)
    )
    conn.commit()
    conn.close()
    return {"status": "ok"}


@app.post("/api/trainer/add-course")
async def trainer_add_course(payload: CourseCreatePayload):
    final_category = payload.custom_category.strip() if payload.category == "أخرى" and payload.custom_category else payload.category
    conn = get_db()
    conn.execute("""
        INSERT INTO courses (title, category, trainer_email, price, resource_url, status, created_at)
        VALUES (?, ?, ?, ?, ?, 'pending_admin', ?)
    """, (
        payload.title.strip(),
        final_category,
        payload.trainer_email.strip(),
        payload.price.strip(),
        (payload.resource_url or "").strip(),
        datetime.now().isoformat()
    ))
    conn.commit()
    conn.close()
    return {"status": "ok"}


@app.post("/api/admin/generate-code")
async def admin_generate_code(payload: AdminCodePayload):
    code = f"RFL-{random.randint(1000, 9999)}"
    conn = get_db()
    conn.execute(
        "INSERT INTO company_codes (company_name, access_code, created_at) VALUES (?, ?, ?)",
        (payload.company_name.strip(), code, datetime.now().isoformat())
    )
    conn.commit()
    conn.close()
    return {"status": "ok", "company_name": payload.company_name.strip(), "access_code": code}


@app.post("/api/admin/approve-deal")
async def admin_approve_deal(payload: AdminDealApprovePayload):
    conn = get_db()
    new_status = "approved_for_company" if payload.decision == "approve" else "rejected"
    conn.execute("""
        UPDATE deals
        SET proposed_price = ?, admin_notes = ?, status = ?
        WHERE id = ?
    """, (payload.final_price.strip(), payload.admin_notes.strip(), new_status, payload.deal_id))
    conn.commit()
    conn.close()
    return {"status": "ok"}


@app.post("/api/admin/approve-course")
async def admin_approve_course(payload: AdminCourseApprovePayload):
    conn = get_db()
    new_status = "approved" if payload.decision == "approve" else "rejected"
    conn.execute("UPDATE courses SET status = ? WHERE id = ?", (new_status, payload.course_id))
    conn.commit()
    conn.close()
    return {"status": "ok"}


@app.post("/api/admin/add-event")
async def admin_add_event(payload: AdminEventPayload):
    conn = get_db()
    conn.execute("""
        INSERT INTO agency_events (title, category, event_time, link_url, created_at)
        VALUES (?, ?, ?, ?, ?)
    """, (payload.title.strip(), payload.category.strip(), payload.event_time.strip(), payload.link_url.strip(), datetime.now().isoformat()))
    conn.commit()
    conn.close()
    return {"status": "ok"}


@app.post("/api/admin/workforce-report")
async def admin_workforce_report(payload: Optional[ReportPayload] = None):
    client = get_gemini_client()
    conn = get_db()
    youth_rows = [dict(r) for r in conn.execute("SELECT skill_level, verified_skills FROM youth").fetchall()]
    deals_rows = [dict(r) for r in conn.execute("SELECT company_name, problem_description, solution_type FROM deals").fetchall()]
    conn.close()
    lang_code = payload.lang if payload and payload.lang else "ar"
    target_lang = LANG_NAMES.get(lang_code, "العربية")

    prompt = f"""
    You are the AI Labor Market Intelligence Agent in Refolda Agency (YOUTH AI AGENT OS).
    Respond strictly in this language: {target_lang}.
    Based on current youth talent data: {json.dumps(youth_rows, ensure_ascii=False)}
    And enterprise problem requests: {json.dumps(deals_rows, ensure_ascii=False)}
    Generate an executive summary for (Workforce Intelligence Report 2026-2027) covering:
1. Most demanded skills by enterprises and local businesses.
2. Detected market skill gaps.
3. Recommended training tracks to launch immediately.
    Write clearly and concisely in {target_lang}.
    """
    response = client.models.generate_content(
        model="gemini-3.1-flash-lite",
        contents=prompt
    )
    return {"status": "ok", "report": response.text}
