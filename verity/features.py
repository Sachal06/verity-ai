"""Rule based forensic signals and language detection.

These signals complement the ML model: they are transparent, cheap, and catch
patterns (look-alike domains, shortened links) that no text classifier can see
reliably.  Each signal carries a weight used in a noisy-OR fusion in engine.py.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, asdict

TLDS = (r"com|net|org|xyz|top|click|link|info|biz|site|online|pk|co|ly|me|cc|tk|ml|"
        r"ga|cf|gq|icu|live|shop|app|vip|club|work")
URL_RE = re.compile(
    r"(?i)\b(?:https?://|www\.)[^\s<>\"']+|\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:%s)(?:/[^\s<>\"']*)?(?![a-z0-9-])" % TLDS
)
SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "cutt.ly", "rb.gy", "is.gd",
              "goo.gl", "shorturl.at", "ow.ly", "tiny.cc"}
RISKY_TLDS = {"xyz", "top", "click", "link", "tk", "ml", "ga", "cf", "gq", "icu",
              "site", "online", "live", "shop", "info", "biz", "cc", "vip", "club", "work"}
OFFICIAL = {
    "easypaisa": ("easypaisa.com.pk",), "jazzcash": ("jazzcash.com.pk",),
    "hbl": ("hbl.com",), "ubl": ("ubl.com.pk",), "meezan": ("meezanbank.com",),
    "nadra": ("nadra.gov.pk",), "bisp": ("bisp.gov.pk",), "fbr": ("fbr.gov.pk",),
    "daraz": ("daraz.pk",), "ptcl": ("ptcl.com.pk",), "telenor": ("telenor.com.pk",),
}

URGENCY_RE = re.compile(
    r"(?i)\b(urgent|immediately|right now|within \d+ hours?|24 hours|today only|"
    r"expires? today|final warning|last chance|fori|foran|abhi|jaldi|warna|"
    r"block ho|band ho|suspend(?:ed)?|freeze)\b|فوری")
# Secrets that are dangerous to hand over in any context.
STRONG_SECRET_RE = re.compile(
    r"(?i)\b(otp|pin|cvv|verification code|6[- ]digit code|4[- ]digit code|cnic|card number)\b|کوڈ")
# Words that are only suspicious when a bank / account context is present: a friend asking
# for the WiFi password is normal, a "bank officer" asking for your password is not.
WEAK_SECRET_RE = re.compile(r"(?i)\b(password|passcode|code)\b|پاسورڈ")
SECRET_CONTEXT_RE = re.compile(
    r"(?i)(account|bank|banking|login|wallet|jazzcash|easypaisa|hbl|ubl|meezan|daraz|nadra|bisp|fbr|ptcl|"
    r"telenor|card|atm|transaction|refund|customer care|head office|security|blocked?|suspend|band ho|whatsapp)")
RECEIVED_RE = re.compile(
    r"(?i)(aya|aaya|ayi|received|sent to|sent you|just sent|texted you|went to your phone|by sms|on sms|mila|bheja gaya)")
ASK_RE = re.compile(
    r"(?i)\b(share|send|tell|forward|provide|give|read out|read it|read me|bata\w*|bhej\w*|de do|dein|enter|reply with|"
    r"confirm|verify|submit)\b|بتائیں|بھیج")
NEGATION_RE = re.compile(
    r"(?i)(never|do not|don'?t|dont|kabhi na|mat |na karein|will never ask|"
    r"not ask|beware|warning|scammers?)")
NEG_SHARE_RE = re.compile(r"(?i)\b(never|do not|don'?t|dont)\s+(share|disclose|give|reveal)\b|kisi ko (na|mat)\b")
MONEY_RE = re.compile(r"(?i)\b(?:rs\.?|pkr)\s?[\d,]+|\b\d+\s?(?:lakh|crore)\b")
ADVANCE_FEE_RE = re.compile(
    r"(?i)(registration fee|joining fee|security (?:deposit|fee)|processing fee|"
    r"delivery (?:fee|charges)|advance payment|tax amount|training fee|"
    r"pehle deposit|fee jama|charges jama|"
    r"(?:pehle|advance)\s+(?:rs\.?\s*)?[\d,]+|[\d,]+\s*(?:rs|rupay|rupees)?\s*advance)")
GUARANTEE_RE = re.compile(
    r"(?i)(guarantee\w*|100% profit|risk[- ]free|zero risk|double your money|"
    r"dugni|dugna|pakka munafa|10x|3 guna)")

ROMAN_URDU_WORDS = {
    "hai", "hain", "ka", "ki", "ke", "ko", "se", "mein", "aap", "ap", "karein",
    "kar", "nahi", "nahin", "abhi", "bata", "dein", "rakam", "wapas", "aur",
    "par", "liye", "hum", "main", "mujhe", "tum", "bhai", "kal", "jaldi", "ho",
    "gaya", "gayi", "raha", "rahi", "warna", "yeh", "woh", "kya", "sirf",
}


@dataclass
class Signal:
    id: str
    label: str
    weight: float
    detail: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def extract_urls(text: str) -> list[str]:
    return [m.group(0).rstrip(".,;:!?)") for m in URL_RE.finditer(text)]


def _host(url: str) -> str:
    u = re.sub(r"(?i)^https?://", "", url)
    u = re.sub(r"(?i)^www\.", "", u)
    return re.split(r"[/?#:]", u, maxsplit=1)[0].lower()


def detect_language(text: str) -> str:
    arabic = sum(1 for c in text if "؀" <= c <= "ۿ")
    latin = sum(1 for c in text if c.isascii() and c.isalpha())
    if arabic and arabic >= latin:
        return "urdu"
    words = re.findall(r"[a-z]+", text.lower())
    if not words:
        return "unknown"
    ratio = sum(w in ROMAN_URDU_WORDS for w in words) / len(words)
    if arabic:
        return "mixed"
    if ratio >= 0.25:
        return "roman-urdu"
    if ratio >= 0.08:
        return "mixed"
    return "english"


def _asks_for_secret(text: str) -> bool:
    """True if a secret (OTP/PIN/...) is being requested, not warned about."""
    # A genuine message that tells you NOT to share the code is a warning, wherever in the
    # message the warning sits ("Use code 4817 to verify ... Don't share this with anyone").
    if NEG_SHARE_RE.search(text):
        return False
    has_context = bool(SECRET_CONTEXT_RE.search(text))
    for regex, strong in ((STRONG_SECRET_RE, True), (WEAK_SECRET_RE, False)):
        for m in regex.finditer(text):
            window = text[max(0, m.start() - 45): m.end() + 45]
            if not ASK_RE.search(window) or NEGATION_RE.search(window):
                continue
            if strong or has_context or RECEIVED_RE.search(window):
                return True
    return False


def analyze_signals(text: str) -> list[Signal]:
    signals: list[Signal] = []
    urls = extract_urls(text)

    for url in urls:
        host = _host(url)
        tld = host.rsplit(".", 1)[-1]
        if host in SHORTENERS:
            signals.append(Signal("short_url", "Shortened link hides the real destination", 0.30, url))
        elif tld in RISKY_TLDS:
            signals.append(Signal("risky_tld", f"Link uses a high-risk domain extension (.{tld})", 0.25, url))
        for brand, domains in OFFICIAL.items():
            if brand in host and not any(host == d or host.endswith("." + d) for d in domains):
                signals.append(Signal("impersonation",
                                      f"Link imitates {brand.title()} but is not its official domain",
                                      0.55, url))
                break
        if host.count("-") >= 2 or re.search(r"\d{3,}", host):
            signals.append(Signal("odd_domain", "Domain name looks auto-generated or padded", 0.10, url))

    if _asks_for_secret(text):
        signals.append(Signal("secret_request", "Asks you to reveal an OTP, PIN, password or CNIC", 0.45))
    if URGENCY_RE.search(text) and not NEGATION_RE.search(text):
        signals.append(Signal("urgency", "Creates artificial urgency or threatens account loss", 0.12))
    if ADVANCE_FEE_RE.search(text):
        signals.append(Signal("advance_fee", "Demands an upfront fee before giving anything", 0.40))
    if GUARANTEE_RE.search(text):
        signals.append(Signal("guarantee", "Promises guaranteed or risk-free returns", 0.30))
    if MONEY_RE.search(text) and urls and re.search(r"(?i)(claim|won|winner|inaam|jeet|prize|reward)", text):
        signals.append(Signal("prize_bait", "Large money prize combined with a link", 0.25))
    return signals


def fuse(ml_risk: float, signals: list[Signal]) -> float:
    """Noisy-OR fusion: independent evidence each reduces the 'safe' chance."""
    safe = 1.0 - ml_risk
    for s in signals:
        safe *= 1.0 - s.weight
    return max(0.0, min(1.0, 1.0 - safe))
