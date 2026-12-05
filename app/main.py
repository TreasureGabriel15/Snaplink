import re, secrets
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import urlparse

from fastapi import FastAPI, Depends, Header, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy import select, delete
from sqlalchemy.orm import Session

from .database import Base, engine, get_db
from .models import Link, Click

Base.metadata.create_all(bind=engine)
STATIC = Path(__file__).resolve().parent.parent / "static"
app = FastAPI(title="Snaplink")
app.mount("/static", StaticFiles(directory=STATIC), name="static")

RESERVED = {"api", "static", "docs", "redoc", "openapi.json", "favicon.ico", "health"}
ALIAS_RE = re.compile(r"^[a-z0-9_-]{3,32}$")
ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"


class LinkIn(BaseModel):
    url: str
    alias: str | None = None  # the custom name, e.g. "my-cv"


def clean_url(raw: str) -> str:
    u = raw.strip()
    if "://" not in u:
        u = "https://" + u
    p = urlparse(u)
    if p.scheme not in ("http", "https") or not p.netloc or len(u) > 2048:
        raise HTTPException(422, "Enter a valid web link")
    return u


def random_code(db: Session) -> str:
    while True:
        code = "".join(secrets.choice(ALPHABET) for _ in range(6))
        if not db.scalar(select(Link).where(Link.code == code)):
            return code


@app.post("/api/links", status_code=201)
def create_link(body: LinkIn, db: Session = Depends(get_db)):
    url = clean_url(body.url)
    alias = (body.alias or "").strip().lower()
    if alias:
        if not ALIAS_RE.match(alias):
            raise HTTPException(422, "Names can use letters, numbers, - and _ (3 to 32 characters)")
        if alias in RESERVED or db.scalar(select(Link).where(Link.code == alias)):
            raise HTTPException(409, "That name is taken. Try another one.")
        code = alias
    else:
        code = random_code(db)
    link = Link(code=code, url=url, delete_token=secrets.token_urlsafe(16))
    db.add(link); db.commit()
    return {"code": code, "url": url, "delete_token": link.delete_token}


@app.get("/api/mine")
def my_links(codes: str, db: Session = Depends(get_db)):
    """Click totals for the codes this browser created (comma separated)."""
    wanted = [c for c in codes.lower().split(",") if c][:100]
    out = []
    for link in db.scalars(select(Link).where(Link.code.in_(wanted))).all():
        n = len(db.scalars(select(Click.id).where(Click.link_id == link.id)).all())
        out.append({"code": link.code, "url": link.url, "clicks": n})
    return out


@app.get("/api/links/{code}/stats")
def stats(code: str, db: Session = Depends(get_db)):
    link = db.scalar(select(Link).where(Link.code == code.lower()))
    if not link:
        raise HTTPException(404, "Link not found")
    clicks = db.scalars(select(Click).where(Click.link_id == link.id)).all()
    today = datetime.utcnow().date()
    days = []
    for i in range(6, -1, -1):
        d = today - timedelta(days=i)
        days.append({"day": d.isoformat(), "count": sum(1 for c in clicks if c.clicked_at.date() == d)})
    refs: dict[str, int] = {}
    for c in clicks:
        host = urlparse(c.referrer).netloc or "Direct"
        refs[host] = refs.get(host, 0) + 1
    top = sorted(refs.items(), key=lambda kv: -kv[1])[:5]
    return {"code": link.code, "url": link.url, "total": len(clicks), "days": days,
            "referrers": [{"source": s, "count": n} for s, n in top],
            "last_click": max((c.clicked_at for c in clicks), default=None)}


@app.delete("/api/links/{code}", status_code=204)
def delete_link(code: str, x_delete_token: str = Header(default=""), db: Session = Depends(get_db)):
    link = db.scalar(select(Link).where(Link.code == code.lower()))
    if not link or not secrets.compare_digest(link.delete_token, x_delete_token):
        raise HTTPException(404, "Link not found")
    db.execute(delete(Click).where(Click.link_id == link.id))
    db.delete(link); db.commit()


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


# Keep this LAST: it catches every other path as a short code.
@app.get("/{code}")
def follow(code: str, request: Request, db: Session = Depends(get_db)):
    link = db.scalar(select(Link).where(Link.code == code.lower()))
    if not link:
        return HTMLResponse("<h1>Link not found</h1><p>This short link doesn’t exist or was deleted.</p>"
                            "<p><a href='/'>Make your own</a></p>", status_code=404)
    db.add(Click(link_id=link.id, referrer=request.headers.get("referer", "")[:300],
                 user_agent=request.headers.get("user-agent", "")[:200]))
    db.commit()
    return RedirectResponse(link.url, status_code=307)
