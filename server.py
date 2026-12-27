#!/usr/bin/env python3
"""ZEEVIP online license API; supports SQLite locally and PostgreSQL in cloud."""
import os, hashlib, secrets, time
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, text

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./zeevip.sqlite3")
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, pool_pre_ping=True, connect_args=connect_args)
ADMIN_TOKEN = os.getenv("ZEE_ADMIN_TOKEN", "")
ONLINE_WINDOW = 300
app = FastAPI(title="ZEEVIP License API", version="1.1.0")


def init_db():
    statements = [
        """CREATE TABLE IF NOT EXISTS licenses (
            key_hash VARCHAR(64) PRIMARY KEY, key_hint VARCHAR(16) NOT NULL,
            status VARCHAR(16) NOT NULL DEFAULT 'active', expires_at BIGINT NULL,
            created_at BIGINT NOT NULL)""",
        """CREATE TABLE IF NOT EXISTS devices (
            device_id VARCHAR(160) PRIMARY KEY,
            key_hash VARCHAR(64) NOT NULL REFERENCES licenses(key_hash),
            first_seen BIGINT NOT NULL, last_seen BIGINT NOT NULL,
            label VARCHAR(120) DEFAULT '')""",
        "CREATE INDEX IF NOT EXISTS idx_devices_key_hash ON devices(key_hash)",
        "CREATE INDEX IF NOT EXISTS idx_devices_last_seen ON devices(last_seen)",
    ]
    with engine.begin() as con:
        for statement in statements:
            con.execute(text(statement))


@app.on_event("startup")
def startup():
    init_db()


def kh(value: str) -> str:
    return hashlib.sha256(value.strip().encode()).hexdigest()


def require_admin(token: str):
    if not ADMIN_TOKEN or not secrets.compare_digest(token or "", ADMIN_TOKEN):
        raise HTTPException(401, "Invalid admin token")


class Activate(BaseModel):
    key: str = Field(min_length=8, max_length=128)
    device_id: str = Field(min_length=8, max_length=160)
    label: str = Field(default="", max_length=120)


@app.get("/")
def root():
    return {"service": "ZEEVIP License API", "status": "running", "health": "/health"}


@app.get("/health")
def health():
    with engine.connect() as con:
        con.execute(text("SELECT 1"))
    return {"ok": True, "service": "ZEEVIP License API"}


@app.post("/activate")
def activate(data: Activate):
    now = int(time.time())
    digest = kh(data.key)
    # A transaction plus row lock serializes activation attempts for one key on PostgreSQL.
    with engine.begin() as con:
        query = "SELECT * FROM licenses WHERE key_hash=:digest"
        if engine.dialect.name == "postgresql":
            query += " FOR UPDATE"
        lic = con.execute(text(query), {"digest": digest}).mappings().first()
        if not lic or lic["status"] != "active":
            raise HTTPException(403, "Key is invalid or disabled")
        if lic["expires_at"] is not None and lic["expires_at"] <= now:
            raise HTTPException(403, "Key has expired")
        bound = con.execute(text("SELECT device_id FROM devices WHERE key_hash=:digest"), {"digest": digest}).first()
        if bound and bound[0] != data.device_id:
            raise HTTPException(403, "This key is already linked to another device")
        # A device ID can only have one current key binding.
        con.execute(text("""INSERT INTO devices(device_id,key_hash,first_seen,last_seen,label)
            VALUES(:device_id,:digest,:now,:now,:label)
            ON CONFLICT(device_id) DO UPDATE SET key_hash=:digest,last_seen=:now,label=:label"""),
            {"device_id": data.device_id, "digest": digest, "now": now, "label": data.label})
        return {"ok": True, "message": "Device authorized", "expires_at": lic["expires_at"]}


@app.post("/heartbeat")
def heartbeat(data: Activate):
    now = int(time.time())
    with engine.begin() as con:
        row = con.execute(text("""SELECT l.status,l.expires_at,d.device_id
            FROM licenses l JOIN devices d ON d.key_hash=l.key_hash WHERE l.key_hash=:digest"""),
            {"digest": kh(data.key)}).mappings().first()
        if (not row or row["status"] != "active" or row["device_id"] != data.device_id
                or (row["expires_at"] is not None and row["expires_at"] <= now)):
            raise HTTPException(403, "License not authorized")
        con.execute(text("UPDATE devices SET last_seen=:now WHERE device_id=:device_id"),
                    {"now": now, "device_id": data.device_id})
    return {"ok": True}


@app.get("/admin/stats")
def stats(x_admin_token: str = Header(default="")):
    require_admin(x_admin_token)
    now = int(time.time())
    with engine.connect() as con:
        count = lambda sql, params={}: con.execute(text(sql), params).scalar_one()
        total_keys = count("SELECT COUNT(*) FROM licenses")
        active_keys = count("SELECT COUNT(*) FROM licenses WHERE status='active'")
        total_devices = count("SELECT COUNT(*) FROM devices")
        online = count("SELECT COUNT(*) FROM devices WHERE last_seen>=:cutoff", {"cutoff": now-ONLINE_WINDOW})
    return {"total_keys": total_keys, "active_keys": active_keys, "total_devices": total_devices,
            "online_devices": online, "offline_devices": total_devices-online}


@app.get("/admin/devices")
def devices(x_admin_token: str = Header(default="")):
    require_admin(x_admin_token)
    now = int(time.time())
    with engine.connect() as con:
        rows = con.execute(text("""SELECT d.device_id,d.label,d.first_seen,d.last_seen,
            l.key_hint,l.status,l.expires_at FROM devices d JOIN licenses l
            ON l.key_hash=d.key_hash ORDER BY d.last_seen DESC""")).mappings().all()
    return [dict(r, online=(r["last_seen"] >= now-ONLINE_WINDOW)) for r in rows]


@app.post("/admin/keys")
def create_key(days: int = 30, x_admin_token: str = Header(default="")):
    require_admin(x_admin_token)
    if days < 0 or days > 36500:
        raise HTTPException(400, "days must be 0..36500 (0 = never expires)")
    key = "ZEE-" + secrets.token_urlsafe(18).replace("-", "").replace("_", "")
    now = int(time.time())
    expires = None if days == 0 else now + days*86400
    with engine.begin() as con:
        con.execute(text("INSERT INTO licenses(key_hash,key_hint,status,expires_at,created_at) VALUES(:hash,:hint,'active',:expires,:now)"),
                    {"hash": kh(key), "hint": key[-6:], "expires": expires, "now": now})
    return {"key": key, "days": days, "expires_at": expires}


@app.post("/admin/revoke/{key}")
def revoke(key: str, x_admin_token: str = Header(default="")):
    require_admin(x_admin_token)
    with engine.begin() as con:
        result = con.execute(text("UPDATE licenses SET status='disabled' WHERE key_hash=:hash"), {"hash": kh(key)})
        if result.rowcount == 0:
            raise HTTPException(404, "Key not found")
    return {"ok": True}


@app.post("/admin/reset/{key}")
def reset(key: str, x_admin_token: str = Header(default="")):
    require_admin(x_admin_token)
    with engine.begin() as con:
        result = con.execute(text("DELETE FROM devices WHERE key_hash=:hash"), {"hash": kh(key)})
    return {"ok": True, "devices_unbound": result.rowcount}
