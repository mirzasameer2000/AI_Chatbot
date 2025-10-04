from typing import Optional

CATEGORIES = {
    "Login": ["password", "login", "signin", "sign in"],
    "Billing": ["invoice", "payment", "card", "billing", "refund"],
    "Technical": ["bug", "error", "issue", "crash", "slow", "network"],
    "Account": ["profile", "email change", "username", "delete account"],
}

def categorize(text: str) -> Optional[str]:
    t = (text or '').lower()
    for name, kws in CATEGORIES.items():
        if any(k in t for k in kws):
            return name
    return None
