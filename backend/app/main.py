from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional
import json, secrets, hashlib
import hmac
import os
import time
from pydantic import Field, BaseModel

from .engines.eligibility import assess
from .data import DEMO_SCHEMES
from .providers import ProviderUnavailable, get_ai_provider
from .database import INTEGRITY_ERRORS, connect, database_kind, initialize_schema

app = FastAPI(title="FormSaathi API", version="1.0")
allowed_origins = [origin.strip() for origin in os.getenv(
    "FORMSAATHI_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
).split(",") if origin.strip()]
app.add_middleware(CORSMiddleware, allow_origins=allowed_origins, allow_credentials=False,
                   allow_methods=["*"], allow_headers=["*"])


def init_db():
    initialize_schema()


init_db()

def seed_scheme_catalog():
    db = connect()
    try:
        for scheme in DEMO_SCHEMES:
            category_id = scheme["category"].lower().replace(" ", "-")
            db.execute("INSERT INTO scheme_categories(id,name) VALUES(?,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name",
                       (category_id, scheme["category"]))
            db.execute(
                "INSERT INTO schemes(id,category_id,name,source_url,data) VALUES(?,?,?,?,?) "
                "ON CONFLICT(id) DO UPDATE SET category_id=excluded.category_id,name=excluded.name,"
                "source_url=excluded.source_url,data=excluded.data",
                (scheme["id"], category_id, scheme["name"], scheme["official_source"],
                 json.dumps(scheme, ensure_ascii=False)),
            )
            for requirement in scheme["eligibility"]:
                db.execute(
                    "INSERT INTO scheme_requirements(scheme_id,requirement_id,label,rule_type,field,rule_value) "
                    "VALUES(?,?,?,?,?,?) ON CONFLICT(scheme_id,requirement_id) DO UPDATE SET "
                    "label=excluded.label,rule_type=excluded.rule_type,field=excluded.field,rule_value=excluded.rule_value",
                    (scheme["id"], requirement["id"], requirement["label"], requirement["type"],
                     requirement["field"], str(requirement.get("value")) if "value" in requirement else None),
                )
            for document in scheme["documents"]:
                db.execute(
                    "INSERT INTO required_documents(scheme_id,document_id,name,purpose,how_to_get,official_url) "
                    "VALUES(?,?,?,?,?,?) ON CONFLICT(scheme_id,document_id) DO UPDATE SET "
                    "name=excluded.name,purpose=excluded.purpose,how_to_get=excluded.how_to_get,"
                    "official_url=excluded.official_url",
                    (scheme["id"], document["id"], document["name"], document["purpose"],
                     document["how"], document.get("link")),
                )
        db.commit()
    finally:
        db.close()


def all_schemes():
    db = connect()
    try:
        rows = db.execute("SELECT data FROM schemes ORDER BY name").fetchall()
        if not rows:
            raise RuntimeError("The scheme catalogue has not been initialized")
        return [json.loads(row["data"]) for row in rows]
    finally:
        db.close()


def find_scheme(scheme_id: Optional[str]):
    return next((scheme for scheme in all_schemes() if scheme["id"] == scheme_id), None)


seed_scheme_catalog()


class AuthRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=254)
    password: str = Field(min_length=8, max_length=128)


class ProfileRequest(BaseModel):
    age: Optional[int] = Field(default=None, ge=0, le=120)
    gender: Optional[str] = Field(default=None, max_length=40)
    state: Optional[str] = Field(default=None, max_length=100)
    district: Optional[str] = Field(default=None, max_length=100)
    annual_income: Optional[int] = Field(default=None, ge=0, le=10_000_000_000)
    residence: Optional[str] = Field(default=None, max_length=40)
    category: Optional[str] = Field(default=None, max_length=40)
    occupation: Optional[str] = Field(default=None, max_length=100)
    disability: bool = False


class DocumentRequest(BaseModel):
    document_id: str = Field(min_length=1, max_length=100)
    status: str = Field(pattern=r"^(Ready|Missing|Needs Review)$")


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=3000)
    scheme_id: Optional[str] = Field(default=None, max_length=100)
    language: str = Field(default="en", pattern=r"^(en|te)$")


class PreparationRequest(BaseModel):
    fullName: Optional[str] = Field(default=None, max_length=120)
    mobile: Optional[str] = Field(default=None, pattern=r"^\+?[0-9\s()-]{8,20}$")
    email: Optional[str] = Field(default=None, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=254)
    dob: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    address: Optional[str] = Field(default=None, max_length=250)
    city: Optional[str] = Field(default=None, max_length=120)
    district: Optional[str] = Field(default=None, max_length=120)
    pin: Optional[str] = Field(default=None, pattern=r"^\d{6}$")
    reference: Optional[str] = Field(default=None, max_length=120)
    notes: Optional[str] = Field(default=None, max_length=1000)

    model_config = {"extra": "forbid"}


def password_hash(value: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", value.encode(), salt, 310_000)
    return f"pbkdf2_sha256${salt.hex()}${digest.hex()}"


def verify_password(value: str, stored: str) -> bool:
    if stored.startswith("pbkdf2_sha256$"):
        _, salt, digest = stored.split("$", 2)
        candidate = hashlib.pbkdf2_hmac("sha256", value.encode(), bytes.fromhex(salt), 310_000)
        return hmac.compare_digest(candidate.hex(), digest)
    return hmac.compare_digest(hashlib.sha256(value.encode()).hexdigest(), stored)


def issue_session(user_id: int, is_demo: bool = False) -> str:
    token = secrets.token_urlsafe(32)
    db = connect()
    now = int(time.time())
    expired_demo_users = db.execute(
        "SELECT user_id FROM sessions WHERE is_demo=1 AND expires_at<=?", (now,)
    ).fetchall()
    db.execute("DELETE FROM sessions WHERE expires_at<=?", (now,))
    for row in expired_demo_users:
        clear_user_data(db, row["user_id"])
    db.execute("INSERT INTO sessions(token_hash,user_id,is_demo,expires_at) VALUES(?,?,?,?)",
               (hashlib.sha256(token.encode()).hexdigest(), user_id, int(is_demo), now + 60 * 60 * 24 * 30))
    db.commit()
    db.close()
    return token


def clear_user_data(db, user_id: int):
    for table in ("profiles", "saved_schemes", "document_status", "assessments", "preparations", "chat_history"):
        db.execute(f"DELETE FROM {table} WHERE user_id=?", (user_id,))
    db.execute("DELETE FROM users WHERE id=?", (user_id,))


def current_user(authorization: str = Header(default="")) -> int:
    token = authorization.removeprefix("Bearer ").strip()
    if not token:
        raise HTTPException(status_code=401, detail="Please sign in")
    db = connect()
    row = db.execute("SELECT user_id,expires_at FROM sessions WHERE token_hash=?",
                     (hashlib.sha256(token.encode()).hexdigest(),)).fetchone()
    if not row or row["expires_at"] <= int(time.time()):
        db.close()
        raise HTTPException(status_code=401, detail="Please sign in")
    db.close()
    return row["user_id"]


@app.get("/api/health")
def health():
    return {"status": "ok", "database": database_kind()}


@app.post("/api/auth/register")
def register(payload: AuthRequest):
    if not payload.name or not payload.name.strip():
        raise HTTPException(422, "Name is required to register")
    db = connect()
    existing = db.execute("SELECT id FROM users WHERE email=?", (payload.email.lower(),)).fetchone()
    if existing:
        db.close()
        raise HTTPException(409, "An account already exists for this email")
    try:
        cur = db.execute("INSERT INTO users(name,email,password) VALUES(?,?,?) RETURNING id",
                         (payload.name.strip(), payload.email.lower(), password_hash(payload.password)))
        user_id = cur.fetchone()["id"]
        db.commit()
    except INTEGRITY_ERRORS:
        db.close()
        raise HTTPException(409, "An account already exists for this email")
    db.close()
    token = issue_session(user_id)
    return {"token": token, "user": {"id": user_id, "name": payload.name.strip(), "email": payload.email.lower()}}


@app.post("/api/auth/login")
def login(payload: AuthRequest):
    db = connect()
    row = db.execute("SELECT * FROM users WHERE email=?", (payload.email.lower(),)).fetchone()
    db.close()
    if not row or not verify_password(payload.password, row["password"]):
        raise HTTPException(401, "Invalid email or password")
    if not row["password"].startswith("pbkdf2_sha256$"):
        db = connect()
        db.execute("UPDATE users SET password=? WHERE id=?", (password_hash(payload.password), row["id"]))
        db.commit()
        db.close()
    token = issue_session(row["id"])
    return {"token": token, "user": {"id": row["id"], "name": row["name"], "email": row["email"]}}


@app.post("/api/auth/demo")
def demo_login():
    db = connect()
    email = f"demo-{secrets.token_hex(12)}@formsaathi.invalid"
    cur = db.execute("INSERT INTO users(name,email,password) VALUES(?,?,?) RETURNING id",
                     ("Demo Citizen", email, password_hash(secrets.token_urlsafe(32))))
    user_id = cur.fetchone()["id"]
    db.commit()
    db.close()
    token = issue_session(user_id, is_demo=True)
    return {"token": token, "user": {"id": user_id, "name": "Demo Citizen", "email": "demo@formsaathi.invalid"}}


@app.post("/api/auth/logout")
def logout(authorization: str = Header(default="")):
    token = authorization.removeprefix("Bearer ").strip()
    if not token:
        raise HTTPException(status_code=401, detail="Please sign in")
    db = connect()
    row = db.execute("SELECT user_id,is_demo FROM sessions WHERE token_hash=?",
                     (hashlib.sha256(token.encode()).hexdigest(),)).fetchone()
    if not row:
        db.close()
        raise HTTPException(status_code=401, detail="Please sign in")
    db.execute("DELETE FROM sessions WHERE token_hash=?", (hashlib.sha256(token.encode()).hexdigest(),))
    if row["is_demo"]:
        clear_user_data(db, row["user_id"])
    db.commit()
    db.close()
    return {"ok": True}


@app.get("/api/auth/me")
def me(authorization: str = Header(default="")):
    user_id = current_user(authorization)
    db = connect()
    row = db.execute("SELECT id,name,email FROM users WHERE id=?", (user_id,)).fetchone()
    db.close()
    if not row:
        raise HTTPException(status_code=401, detail="Please sign in")
    return {"id": row["id"], "name": row["name"], "email": row["email"]}


@app.get("/api/profile")
def get_profile(authorization: str = Header(default="")):
    user_id = current_user(authorization)
    db = connect()
    row = db.execute("SELECT * FROM profiles WHERE user_id=?", (user_id,)).fetchone()
    db.close()
    return dict(row) if row else {}


@app.put("/api/profile")
def save_profile(payload: ProfileRequest, authorization: str = Header(default="")):
    user_id = current_user(authorization)
    db = connect()
    db.execute("""INSERT INTO profiles(user_id,age,gender,state,district,annual_income,residence,category,occupation,disability)
                  VALUES(?,?,?,?,?,?,?,?,?,?)
                  ON CONFLICT(user_id) DO UPDATE SET age=excluded.age,gender=excluded.gender,state=excluded.state,
                  district=excluded.district,annual_income=excluded.annual_income,residence=excluded.residence,
                  category=excluded.category,occupation=excluded.occupation,disability=excluded.disability""",
               (user_id, payload.age, payload.gender, payload.state, payload.district, payload.annual_income,
                payload.residence, payload.category, payload.occupation, int(payload.disability)))
    db.commit()
    db.close()
    return {"ok": True}


@app.get("/api/schemes")
def schemes(search: str = "", category: str = "", state: str = ""):
    result = all_schemes()
    if search:
        q = search.lower()
        result = [s for s in result if q in json.dumps(s).lower()]
        result.sort(key=lambda s: (
            3 if q == s["name"].lower() else
            2 if q in s["name"].lower() else
            1 if q in s["summary"].lower() else 0
        ), reverse=True)
    if category:
        result = [s for s in result if s["category"] == category]
    if state:
        result = [s for s in result if state in s["states"] or "All India" in s["states"]]
    return result


@app.get("/api/schemes/{scheme_id}")
def scheme_detail(scheme_id: str):
    scheme = find_scheme(scheme_id)
    if scheme:
        return scheme
    raise HTTPException(404, "Scheme not found")


@app.post("/api/schemes/{scheme_id}/save")
def save_scheme(scheme_id: str, authorization: str = Header(default="")):
    user_id = current_user(authorization)
    if not find_scheme(scheme_id):
        raise HTTPException(404, "Scheme not found")
    db = connect()
    db.execute("INSERT INTO saved_schemes(user_id,scheme_id) VALUES(?,?) ON CONFLICT(user_id,scheme_id) DO NOTHING",
               (user_id, scheme_id))
    db.commit()
    db.close()
    return {"saved": True}


@app.delete("/api/schemes/{scheme_id}/save")
def unsave_scheme(scheme_id: str, authorization: str = Header(default="")):
    user_id = current_user(authorization)
    if not find_scheme(scheme_id):
        raise HTTPException(404, "Scheme not found")
    db = connect()
    db.execute("DELETE FROM saved_schemes WHERE user_id=? AND scheme_id=?", (user_id, scheme_id))
    db.commit()
    db.close()
    return {"saved": False}


@app.get("/api/readiness")
def readiness_overview(authorization: str = Header(default="")):
    user_id = current_user(authorization)
    db = connect()
    saved_ids = [row["scheme_id"] for row in db.execute(
        "SELECT scheme_id FROM saved_schemes WHERE user_id=? ORDER BY scheme_id", (user_id,)
    ).fetchall()]
    profile_row = db.execute("SELECT * FROM profiles WHERE user_id=?", (user_id,)).fetchone()
    profile = dict(profile_row) if profile_row else {}
    items = []
    for scheme_id in saved_ids:
        scheme = find_scheme(scheme_id)
        if not scheme:
            continue
        report = assess(profile, scheme)
        db.execute("INSERT INTO assessments(user_id,scheme_id,report) VALUES(?,?,?) "
                   "ON CONFLICT(user_id,scheme_id) DO UPDATE SET report=excluded.report",
                   (user_id, scheme_id, json.dumps(report)))
        statuses = {row["document_id"]: row["status"] for row in db.execute(
            "SELECT document_id,status FROM document_status WHERE user_id=? AND scheme_id=?", (user_id, scheme_id)
        ).fetchall()}
        ready_documents = sum(statuses.get(doc["id"], "Missing") == "Ready" for doc in scheme["documents"])
        preparation = db.execute(
            "SELECT data FROM preparations WHERE user_id=? AND scheme_id=?", (user_id, scheme_id)
        ).fetchone()
        items.append({
            "scheme": scheme,
            "assessment": report,
            "documents_ready": ready_documents,
            "documents_total": len(scheme["documents"]),
            "preparation_saved": bool(preparation and json.loads(preparation["data"])),
            "next_action": (
                "Continue application preparation" if preparation and json.loads(preparation["data"])
                else "Prepare required documents" if ready_documents < len(scheme["documents"])
                else report["next_action"]
            ),
        })
    db.close()
    return {"saved_schemes": items, "saved_count": len(items)}


@app.get("/api/readiness/{scheme_id}")
def readiness(scheme_id: str, authorization: str = Header(default="")):
    user_id = current_user(authorization)
    scheme = find_scheme(scheme_id)
    if not scheme:
        raise HTTPException(404, "Scheme not found")
    db = connect()
    row = db.execute("SELECT * FROM profiles WHERE user_id=?", (user_id,)).fetchone()
    profile = dict(row) if row else {}
    report = assess(profile, scheme)
    db.execute("INSERT INTO assessments(user_id,scheme_id,report) VALUES(?,?,?) "
               "ON CONFLICT(user_id,scheme_id) DO UPDATE SET report=excluded.report",
               (user_id, scheme_id, json.dumps(report)))
    db.commit()
    db.close()
    return report


@app.get("/api/documents/{scheme_id}")
def documents(scheme_id: str, authorization: str = Header(default="")):
    user_id = current_user(authorization)
    scheme = find_scheme(scheme_id)
    if not scheme:
        raise HTTPException(404, "Scheme not found")
    db = connect()
    statuses = {r["document_id"]: r["status"] for r in db.execute(
        "SELECT document_id,status FROM document_status WHERE user_id=? AND scheme_id=?", (user_id, scheme_id))}
    db.close()
    return [{"id": d["id"], **d, "status": statuses.get(d["id"], "Missing")} for d in scheme["documents"]]


@app.put("/api/documents/{scheme_id}")
def update_document(scheme_id: str, payload: DocumentRequest, authorization: str = Header(default="")):
    user_id = current_user(authorization)
    scheme = find_scheme(scheme_id)
    if not scheme:
        raise HTTPException(404, "Scheme not found")
    if not any(document["id"] == payload.document_id for document in scheme["documents"]):
        raise HTTPException(404, "Document not found for this scheme")
    db = connect()
    db.execute("""INSERT INTO document_status(user_id,scheme_id,document_id,status) VALUES(?,?,?,?)
                  ON CONFLICT(user_id,scheme_id,document_id) DO UPDATE SET status=excluded.status""",
               (user_id, scheme_id, payload.document_id, payload.status))
    db.commit()
    db.close()
    return {"ok": True}


@app.get("/api/preparation/{scheme_id}")
def get_preparation(scheme_id: str, authorization: str = Header(default="")):
    user_id = current_user(authorization)
    if not find_scheme(scheme_id):
        raise HTTPException(404, "Scheme not found")
    db = connect()
    row = db.execute("SELECT data FROM preparations WHERE user_id=? AND scheme_id=?", (user_id, scheme_id)).fetchone()
    db.close()
    return json.loads(row["data"]) if row else {}


@app.put("/api/preparation/{scheme_id}")
def save_preparation(scheme_id: str, payload: PreparationRequest, authorization: str = Header(default="")):
    user_id = current_user(authorization)
    if not find_scheme(scheme_id):
        raise HTTPException(404, "Scheme not found")
    db = connect()
    db.execute("""INSERT INTO preparations(user_id,scheme_id,data) VALUES(?,?,?)
                  ON CONFLICT(user_id,scheme_id) DO UPDATE SET data=excluded.data""",
               (user_id, scheme_id, json.dumps(payload.model_dump(exclude_none=True))))
    db.commit()
    db.close()
    return {"ok": True}


@app.post("/api/chat")
def chat(payload: ChatRequest, authorization: str = Header(default="")):
    user_id = current_user(authorization)
    scheme = find_scheme(payload.scheme_id)
    if payload.scheme_id and not scheme:
        raise HTTPException(404, "Scheme not found")
    try:
        reply = get_ai_provider().reply(payload.message, scheme, payload.language)
    except ProviderUnavailable as exc:
        raise HTTPException(502, "Assistant service is currently unavailable. Please try again.") from exc
    db = connect()
    db.execute("INSERT INTO chat_history(user_id,scheme_id,role,content) VALUES(?,?,?,?)",
               (user_id, payload.scheme_id or "", "user", payload.message))
    db.execute("INSERT INTO chat_history(user_id,scheme_id,role,content) VALUES(?,?,?,?)",
               (user_id, payload.scheme_id or "", "assistant", reply))
    db.commit()
    db.close()
    return {"reply": reply}


@app.get("/api/chat/history")
def chat_history(scheme_id: Optional[str] = None, authorization: str = Header(default="")):
    user_id = current_user(authorization)
    db = connect()
    if scheme_id:
        rows = db.execute(
            "SELECT role,content FROM chat_history WHERE user_id=? AND scheme_id=? ORDER BY id DESC LIMIT 20",
            (user_id, scheme_id),
        ).fetchall()
    else:
        rows = db.execute(
            "SELECT role,content FROM chat_history WHERE user_id=? ORDER BY id DESC LIMIT 20", (user_id,)
        ).fetchall()
    db.close()
    return [{"role": row["role"], "text": row["content"]} for row in reversed(rows)]


@app.get("/api/dashboard")
def dashboard(authorization: str = Header(default="")):
    user_id = current_user(authorization)
    db = connect()
    profile = db.execute("SELECT * FROM profiles WHERE user_id=?", (user_id,)).fetchone()
    saved_rows = db.execute("SELECT scheme_id FROM saved_schemes WHERE user_id=?", (user_id,)).fetchall()
    saved_ids = {row["scheme_id"] for row in saved_rows}
    saved_count = len(saved_ids)
    ready_count = db.execute("SELECT COUNT(*) AS n FROM document_status WHERE user_id=? AND status='Ready'",
                             (user_id,)).fetchone()["n"]
    saved_progress = []
    pending_count = 0
    for scheme_id in saved_ids:
        scheme = find_scheme(scheme_id)
        if not scheme:
            continue
        statuses = {row["document_id"]: row["status"] for row in db.execute(
            "SELECT document_id,status FROM document_status WHERE user_id=? AND scheme_id=?",
            (user_id, scheme_id),
        ).fetchall()}
        done = sum(statuses.get(doc["id"], "Missing") == "Ready" for doc in scheme["documents"])
        pending_count += len(scheme["documents"]) - done
        prep = db.execute("SELECT data FROM preparations WHERE user_id=? AND scheme_id=?",
                          (user_id, scheme_id)).fetchone()
        saved_progress.append({
            "scheme": scheme,
            "documents_ready": done,
            "documents_total": len(scheme["documents"]),
            "preparation_saved": bool(prep and json.loads(prep["data"])),
        })
    db.close()
    profile_data = dict(profile) if profile else {}
    recommendations = [
        scheme for scheme in sorted(
            all_schemes(),
            key=lambda scheme: (
                assess(profile_data, scheme)["score"]
                + (10 if profile_data.get("state") in scheme["states"] else 0)
            ),
            reverse=True,
        ) if scheme["id"] not in saved_ids
    ][:3]
    return {"saved_schemes": saved_count, "documents_ready": ready_count,
            "pending_documents": pending_count, "saved_progress": saved_progress,
            "profile_complete": bool(profile),
            "recommendations": recommendations}
