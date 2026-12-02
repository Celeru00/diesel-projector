import re
from datetime import date, datetime

AMOUNT = r"P(?:hp)?\s*(\d+(?:\.\d+)?)\s*(?:L/|/\s*L(?:iter)?|/\s*liter)?(?:\s*(?:-|–|to)\s*P(?:hp)?\s*(\d+(?:\.\d+)?)\s*(?:L/|/\s*L(?:iter)?)?)?"
DATE = r"(\d{1,2})\s+([A-Za-z]+),?\s+(\d{4})"


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def parse_effective_date(text: str) -> date | None:
    text = normalize(text)
    m = re.search(r"As of\s+" + DATE, text, re.I)
    if not m:
        return None
    try:
        return datetime.strptime(f"{m.group(1)} {m.group(2)} {m.group(3)}", "%d %B %Y").date()
    except ValueError:
        return None


def _domestic_section(text: str) -> str:
    start = text.upper().find("DOMESTIC OIL PRICES")
    if start < 0:
        return ""
    end = text.find("price movement this year", start)
    return text[start : end if end > 0 else None]


def parse_diesel_change(text: str) -> tuple[float, float] | None:
    section = _domestic_section(normalize(text))
    if not section:
        return None
    m = re.search(r"diesel\s+(increased|decreased)\s+by:?\s*" + AMOUNT, section, re.I)
    if m:
        verb, low, high = m.group(1), m.group(2), m.group(3)
    else:
        verb = low = high = None
        for v in re.finditer(r"(increased|decreased)\s+by", section, re.I):
            window = section[v.end() : v.end() + 400]
            nxt = re.search(r"(increased|decreased)\s+by", window, re.I)
            window = window[: nxt.start()] if nxt else window
            a = re.search(AMOUNT + r"\s*for\s+diesel", window, re.I)
            if a:
                verb, low, high = v.group(1), a.group(1), a.group(2)
                break
    if low is None:
        return None
    sign = -1.0 if verb.lower() == "decreased" else 1.0
    a, b = sign * float(low), sign * float(high or low)
    return min(a, b), max(a, b)


def parse_oil_monitor(text: str) -> dict | None:
    day = parse_effective_date(text)
    change = parse_diesel_change(text)
    if day is None or change is None:
        return None
    low, high = change
    return {"effective_date": day, "diesel": round((low + high) / 2, 2), "diesel_low": low, "diesel_high": high}
