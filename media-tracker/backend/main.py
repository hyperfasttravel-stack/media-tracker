import os
import hashlib
import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from parser import parse_media_title
from fastapi.staticfiles import StaticFiles
from pathlib import Path

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.getenv("SUPABASE_SECRET_KEY", "")
SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip().rstrip("/").removesuffix("/rest/v1")


app = FastAPI(title="MediaTracker API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class WatchEvent(BaseModel):
    raw_title: str = Field(..., min_length=1)
    duration_min: int = Field(default=24, ge=1, le=600)
    category_hint: str | None = None
    season: int | None = None
    episode: int | None = None


class ReviewEvent(BaseModel):
    media_id: int
    status: str = Field(default="watching")
    rating: int | None = Field(default=None, ge=1, le=10)
    note: str | None = None


def sb_headers() -> dict:
    return {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
        "Prefer": "return=representation",
    }


async def get_user_by_token(token: str | None) -> dict:
    if not token:
        raise HTTPException(status_code=401, detail="Отсутствует X-Api-Token")
    async with httpx.AsyncClient(timeout=25) as client:
        r = await client.get(
            f"{SUPABASE_URL}/rest/v1/profiles",
            params={"api_token": f"eq.{token}", "select": "*"},
            headers=sb_headers(),
        )
        rows = r.json() if r.status_code == 200 else []
        if not rows:
            raise HTTPException(status_code=403, detail="Неверный API-токен")
        return rows[0]


async def fetch_poster_meta(title: str, category: str) -> dict:
    if category != "anime":
        return {}
    try:
        shiki_base = "https://" + "shikimori.one"
        async with httpx.AsyncClient(timeout=6, headers={"User-Agent": "MediaTracker/1.0"}) as client:
            r = await client.get(f"{shiki_base}/api/animes", params={"search": title, "limit": 1})
            items = r.json() if r.status_code == 200 else []
            if items:
                it = items[0]
                img = (it.get("image") or {}).get("original")
                return {
                    "title_ru": it.get("russian") or title,
                    "title_orig": it.get("name"),
                    "poster_url": f"{shiki_base}{img}" if img else None,
                    "total_episodes": it.get("episodes") or None,
                    "external_id": str(it.get("id")),
                }
    except Exception:
        pass
    return {}


@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "MediaTracker"}

class AuthRequest(BaseModel):
    email: str = Field(..., min_length=4)
    password: str = Field(..., min_length=4)
    username: str | None = None

def hash_pwd(pwd: str) -> str:
    return hashlib.sha256(pwd.encode("utf-8")).hexdigest()

@app.post("/api/auth")
async def auth_user(req: AuthRequest):
    email_clean = req.email.strip().lower()
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(
            f"{SUPABASE_URL}/rest/v1/profiles",
            params={"email": f"eq.{email_clean}", "select": "*"},
            headers=sb_headers(),
        )
        if r.status_code >= 400:
            raise HTTPException(status_code=500, detail=f"Ошибка БД: {r.text}")
        rows = r.json()

        if rows:
            user = rows[0]
            # Проверяем пароль (поддерживает и обычный стартовый пароль, и хэш)
            if user.get("password_hash") not in (req.password, hash_pwd(req.password)):
                raise HTTPException(status_code=401, detail="Неверный пароль для этого Email")
            return {"profile": user, "is_new": False}

        # Регистрация нового пользователя
        nick = (req.username or email_clean.split("@")[0]).strip()
        r_ins = await client.post(
            f"{SUPABASE_URL}/rest/v1/profiles",
            json={"email": email_clean, "password_hash": hash_pwd(req.password), "username": nick},
            headers=sb_headers(),
        )
        if r_ins.status_code >= 400:
            raise HTTPException(status_code=500, detail=r_ins.text)
        return {"profile": r_ins.json()[0], "is_new": True}

@app.post("/api/watch")
async def track_watch(event: WatchEvent, x_api_token: str | None = Header(default=None)):
    user = await get_user_by_token(x_api_token)
    parsed = parse_media_title(event.raw_title, event.duration_min, event.category_hint)
    if event.season:
        parsed["season"] = event.season
    if event.episode:
        parsed["episode"] = event.episode

    async with httpx.AsyncClient(timeout=10) as client:
        # 1. Ищем тайтл в справочнике или создаём с подтяжкой обложки
        r_find = await client.get(
            f"{SUPABASE_URL}/rest/v1/media_items",
            params={"slug": f"eq.{parsed['slug']}", "select": "*"},
            headers=sb_headers(),
        )
        existing = r_find.json() if r_find.status_code == 200 else []

        if existing:
            media = existing[0]
        else:
            meta = await fetch_poster_meta(parsed["title_ru"], parsed["category"])
            payload = {
                "slug": parsed["slug"],
                "category": parsed["category"],
                "title_ru": meta.get("title_ru") or parsed["title_ru"],
                "title_orig": meta.get("title_orig"),
                "poster_url": meta.get("poster_url"),
                "total_episodes": meta.get("total_episodes"),
                "external_id": meta.get("external_id"),
            }
            r_ins = await client.post(f"{SUPABASE_URL}/rest/v1/media_items", json=payload, headers=sb_headers())
            if r_ins.status_code >= 400:
                raise HTTPException(status_code=500, detail=r_ins.text)
            media = r_ins.json()[0]

        # 2. Пишем серию в историю (дубликаты игнорируются уникальным индексом)
        hist_headers = {**sb_headers(), "Prefer": "resolution=ignore-duplicates,return=representation"}
        r_hist = await client.post(
            f"{SUPABASE_URL}/rest/v1/history",
            json={
                "user_id": user["id"],
                "media_id": media["id"],
                "season": parsed["season"],
                "episode": parsed["episode"],
                "duration_min": event.duration_min,
            },
            headers=hist_headers,
        )
        is_new = bool(r_hist.json()) if r_hist.status_code == 200 else False

        # 3. Возвращаем обновлённый профиль (уже после срабатывания SQL-триггеров)
        updated_user = await get_user_by_token(x_api_token)
        return {
            "recorded": is_new,
            "media": media,
            "season": parsed["season"],
            "episode": parsed["episode"],
            "profile": updated_user,
        }


@app.post("/api/review")
async def save_review(event: ReviewEvent, x_api_token: str | None = Header(default=None)):
    user = await get_user_by_token(x_api_token)
    upsert_headers = {**sb_headers(), "Prefer": "resolution=merge-duplicates,return=representation"}
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.post(
            f"{SUPABASE_URL}/rest/v1/reviews",
            params={"on_conflict": "user_id,media_id"},
            json={
                "user_id": user["id"],
                "media_id": event.media_id,
                "status": event.status,
                "rating": event.rating,
                "note": event.note,
            },
            headers=upsert_headers,
        )
        if r.status_code >= 400:
            raise HTTPException(status_code=500, detail=r.text)
        return {"review": r.json()[0]}


@app.get("/api/dashboard")
async def get_dashboard(x_api_token: str | None = Header(default=None)):
    user = await get_user_by_token(x_api_token)
    async with httpx.AsyncClient(timeout=25) as client:
        r_hist = await client.get(
            f"{SUPABASE_URL}/rest/v1/history",
            params={"user_id": f"eq.{user['id']}", "select": "*,media_items(*)", "order": "watched_at.desc", "limit": 50},
            headers=sb_headers(),
        )
        r_rev = await client.get(
            f"{SUPABASE_URL}/rest/v1/reviews",
            params={"user_id": f"eq.{user['id']}", "select": "*,media_items(*)", "order": "updated_at.desc"},
            headers=sb_headers(),
        )
        r_ach = await client.get(
            f"{SUPABASE_URL}/rest/v1/achievements",
            params={"select": "*"},
            headers=sb_headers(),
        )
        r_uach = await client.get(
            f"{SUPABASE_URL}/rest/v1/user_achievements",
            params={"user_id": f"eq.{user['id']}", "select": "*"},
            headers=sb_headers(),
        )
    return {
        "profile": user,
        "history": r_hist.json() if r_hist.status_code == 200 else [],
        "reviews": r_rev.json() if r_rev.status_code == 200 else [],
        "achievements": r_ach.json() if r_ach.status_code == 200 else [],
        "unlocked": r_uach.json() if r_uach.status_code == 200 else [],
    }

WEB_DIR = Path(__file__).resolve().parent.parent / "web"
app.mount("/", StaticFiles(directory=str(WEB_DIR), html=True), name="web")

