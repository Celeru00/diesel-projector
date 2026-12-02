import re
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import unquote, urlparse

import pandas as pd
import pypdf
import requests

from fuelcast.config import DOE_CSV, RAW_DIR
from fuelcast.domain.doe_parser import parse_oil_monitor

LISTING_URL = "https://doe.gov.ph/data-and-prices/liquid-fuels/oil-monitor"
PDF_DIR = RAW_DIR / "doe_oil_monitor"
HEADERS = {"User-Agent": "Mozilla/5.0 (fuelcast student project)"}
COLUMNS = ["effective_date", "diesel", "diesel_low", "diesel_high", "source"]


@dataclass
class ScrapeResult:
    rows: pd.DataFrame
    skipped: list[str] = field(default_factory=list)
    downloaded: int = 0


def pdf_links(html: str) -> list[str]:
    links = re.findall(r'href="([^"]+?\.pdf(?:\?[^"]*)?)"', html, re.I)
    return list(dict.fromkeys(u.replace("&amp;", "&") for u in links if "oil" in unquote(u).lower() and "monitor" in unquote(u).lower()))


def fetch_listing(url: str = LISTING_URL) -> str:
    resp = requests.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    return resp.text


def _cache_name(url: str) -> str:
    name = unquote(Path(urlparse(url).path).name)
    return re.sub(r"[^A-Za-z0-9._-]+", "_", name)


def download(url: str, folder: Path = PDF_DIR) -> tuple[Path, bool]:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / _cache_name(url)
    if path.exists() and path.stat().st_size > 0:
        return path, False
    resp = requests.get(url, headers=HEADERS, timeout=60)
    resp.raise_for_status()
    path.write_bytes(resp.content)
    return path, True


def pdf_text(path: Path) -> str:
    return " ".join(page.extract_text() or "" for page in pypdf.PdfReader(path).pages)


def scrape(url: str = LISTING_URL, folder: Path = PDF_DIR) -> ScrapeResult:
    links = pdf_links(fetch_listing(url))
    rows, skipped, downloaded = [], [], 0
    for link in links:
        try:
            path, fresh = download(link, folder)
            downloaded += fresh
            parsed = parse_oil_monitor(pdf_text(path))
        except Exception as e:
            skipped.append(f"{_cache_name(link)}: {type(e).__name__}")
            continue
        if parsed is None:
            skipped.append(f"{_cache_name(link)}: no diesel adjustment found")
            continue
        if pd.Timestamp(parsed["effective_date"]).day_of_week != 1:
            skipped.append(f"{_cache_name(link)}: {parsed['effective_date']} is not a Tuesday")
            continue
        rows.append({**parsed, "source": "DOE Oil Monitor"})
    df = pd.DataFrame(rows, columns=COLUMNS)
    if not df.empty:
        df["effective_date"] = pd.to_datetime(df["effective_date"])
        df = df.drop_duplicates("effective_date", keep="last").sort_values("effective_date").reset_index(drop=True)
    return ScrapeResult(df, skipped, downloaded)


def merge_into_csv(scraped: pd.DataFrame, path: Path = DOE_CSV) -> pd.DataFrame:
    if path.exists():
        existing = pd.read_csv(path, parse_dates=["effective_date"])
        for col in COLUMNS:
            if col not in existing:
                existing[col] = "manual" if col == "source" else pd.NA
        existing = existing[COLUMNS]
    else:
        existing = pd.DataFrame(columns=COLUMNS)
    merged = pd.concat([existing.dropna(axis=1, how="all"), scraped.dropna(axis=1, how="all")], ignore_index=True)
    merged = merged.reindex(columns=COLUMNS)
    merged["effective_date"] = pd.to_datetime(merged["effective_date"])
    merged = merged.drop_duplicates("effective_date", keep="last").sort_values("effective_date").reset_index(drop=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    out = merged.copy()
    out["effective_date"] = out["effective_date"].dt.strftime("%Y-%m-%d")
    out.to_csv(path, index=False)
    return merged
