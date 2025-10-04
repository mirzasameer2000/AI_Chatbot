from pathlib import Path
import json, time

_cache = {"path": None ,"mtime": 0.0, "solutions":[]}

DEFAULT_SOLUTIONS = [
    {"keywords": ["forgot password","reset password","can't login","cant login","password reset"],
     "category": "Login",
     "reply": "Use the 'Forgot password' link. If the email doesn’t arrive, check Spam and reply here."},
    {"keywords": ["payment failed","card declined","billing issue","invoice"],
     "category": "Billing",
     "reply": "Please recheck card details or try another method. If it still fails, reply with last 4 digits and the time of the attempt."},
    {"keywords": ["refund","money back"],
     "category": "Billing",
     "reply": "Reply with your order ID and a short note; we’ll review right away."}
]

def _load(path: Path):
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        return data if isinstance(data, list) else []
    except Exception:
        return []

def load_solutions(path: Path) -> list:
    global _cache
    mtime = path.stat().st_mtime if path.exists() else 0.0
    if _cache["path"] != str(path) or _cache["mtime"] != mtime:
        _cache = {"path": str(path), "mtime": mtime, "solutions": _load(path)}
    return _cache["solutions"] or DEFAULT_SOLUTIONS

def prefilter(text: str, solutions_path: Path):
    """Return (reply_text, category_name) if a canned pattern matches."""
    t = (text or '').lower()
    for entry in load_solutions(solutions_path):
        if any(k in t for k in entry.get("keywords", [])):
            return entry.get("reply"), entry.get("category")
    return None, None
