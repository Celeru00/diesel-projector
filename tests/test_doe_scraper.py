from datetime import date

import pandas as pd
import pytest

from fuelcast.application import pipeline
from fuelcast.domain.doe_parser import parse_diesel_change, parse_effective_date, parse_oil_monitor
from fuelcast.infrastructure import doe_scraper
from fuelcast.infrastructure.doe import load_doe

HEADER = "OIL MONITOR As of 24 November 2026 WORLD OIL PRICES ... DOMESTIC OIL PRICES Oil companies implemented price adjustments effective 24 November 2026. "
FOOTER = " The 47th price movement this year resulted in a total net increase of: • P50.75/liter for gasoline, • P54.13/liter for diesel"


def doc(body: str) -> str:
    return HEADER + body + FOOTER


@pytest.mark.parametrize(
    "body, expected",
    [
        ("Domestic pump prices decreased by: • Php 3.00L for gasoline, • Php 2.60/L for diesel, and • Php 1.60/L for kerosene", (-2.60, -2.60)),
        ("Domestic pump prices increased by: • Php 4.80/L to Php 4.88/L for gasoline, • Php 8.80/L to Php 8.82/L for diesel, and • Php 6.40/L for kerosene", (8.80, 8.82)),
        ("Domestic pump prices increased by Php3.50 - Php3.65/L for gasoline, Php10.00 - Php10.68/L for diesel, and Php11.60 - Php 11.77/L for kerosene.", (10.00, 10.68)),
        ("Domestic pump prices increased by Php6.80/L for gasoline, Php7.30 – Php7.32/L for diesel, and Php4.20 - Php 4.22/L for kerosene.", (7.30, 7.32)),
        ("Domestic pump prices increased by: • Php 1.90/L to Php 1.93L/ for gasoline Meanwhile, domestic pump prices for diesel decreased by Php 1.30/L.", (-1.30, -1.30)),
        ("Domestic pump prices decreased by: • Php 4.30/L for gasoline, and • Php 1.00/L for kerosene Meanwhile, domestic pump prices for diesel increased by Php 2.60/L.", (2.60, 2.60)),
        ("Domestic pump prices decreased by Php4.70/L to Php 5.00/L for gasoline, Php4.30/L to Php 5.00/L for diesel, and Php4.88/L for kerosene.", (-5.00, -4.30)),
    ],
)
def test_parses_every_wording_seen_in_doe_reports(body, expected):
    assert parse_diesel_change(doc(body)) == pytest.approx(expected)


def test_full_parse_uses_middle_of_range():
    row = parse_oil_monitor(doc("Domestic pump prices increased by Php10.00 - Php10.68/L for diesel."))
    assert row == {"effective_date": date(2026, 11, 24), "diesel": 10.34, "diesel_low": 10.0, "diesel_high": 10.68}


def test_report_without_diesel_figure_is_skipped():
    assert parse_oil_monitor(doc("Domestic pump prices increased by Php 1.00/L for gasoline.")) is None
    assert parse_oil_monitor("A page with no domestic price section") is None


def test_effective_date():
    assert parse_effective_date("OIL MONITOR As of 07 March 2023 ...") == date(2023, 3, 7)
    assert parse_effective_date("no date here") is None


def test_pdf_links_keep_only_oil_monitor_reports():
    html = (
        '<a href="https://cdn.example/api/media/file/Oil%20Monitor%2024%20November.pdf?prefix=dev%2Fmedia">x</a>'
        '<a href="https://cdn.example/api/media/file/Oil%20Monitor%2024%20November.pdf?prefix=dev%2Fmedia">dup</a>'
        '<a href="https://cdn.example/LPG%20Monitor.pdf">lpg</a>'
        '<a href="/about">about</a>'
    )
    assert doe_scraper.pdf_links(html) == ["https://cdn.example/api/media/file/Oil%20Monitor%2024%20November.pdf?prefix=dev%2Fmedia"]


def test_scrape_reads_reports_and_skips_bad_ones(tmp_path, monkeypatch):
    texts = {
        "Oil_Monitor_24_November.pdf": doc("Domestic pump prices decreased by: • Php 2.60/L for diesel"),
        "Oil_Monitor_17_November.pdf": doc("Domestic pump prices increased by Php 1.00/L for gasoline.").replace("24 November", "17 November"),
        "Oil_Monitor_19_November.pdf": doc("Domestic pump prices decreased by: • Php 1.00/L for diesel").replace("As of 24 November", "As of 19 November"),
    }
    html = "".join(f'<a href="https://cdn.example/{name.replace("_", "%20")}">r</a>' for name in texts)
    monkeypatch.setattr(doe_scraper, "fetch_listing", lambda url=None: html)
    monkeypatch.setattr(doe_scraper, "download", lambda url, folder: (folder / doe_scraper._cache_name(url), True))
    monkeypatch.setattr(doe_scraper, "pdf_text", lambda path: texts[path.name])
    result = doe_scraper.scrape(folder=tmp_path)
    assert result.rows["effective_date"].tolist() == [pd.Timestamp("2026-11-24")]
    assert result.rows["diesel"].tolist() == [-2.60]
    assert len(result.skipped) == 2
    assert any("no diesel" in s for s in result.skipped)
    assert any("not a Tuesday" in s for s in result.skipped)


def test_merge_keeps_manual_rows_and_updates_scraped_weeks(tmp_path):
    path = tmp_path / "doe.csv"
    path.write_text("effective_date,diesel\n2024-01-02,1.00\n2026-11-24,-9.99\n")
    scraped = pd.DataFrame(
        {"effective_date": pd.to_datetime(["2026-11-24", "2026-11-17"]), "diesel": [-2.60, -3.80], "diesel_low": [-2.60, -3.80], "diesel_high": [-2.60, -3.80], "source": "DOE Oil Monitor"}
    )
    merged = doe_scraper.merge_into_csv(scraped, path)
    assert merged["effective_date"].dt.strftime("%Y-%m-%d").tolist() == ["2024-01-02", "2026-11-17", "2026-11-24"]
    assert merged.set_index("effective_date").loc["2026-11-24", "diesel"] == -2.60
    assert merged.set_index("effective_date").loc["2024-01-02", "source"] == "manual"
    loaded = load_doe(path)
    assert loaded["diesel"].tolist() == [1.00, -3.80, -2.60]


def test_pipeline_keeps_going_when_doe_site_is_down(monkeypatch):
    def down():
        raise ConnectionError("DOE site unreachable")

    monkeypatch.setattr(pipeline, "scrape", down)
    status = pipeline.stage_doe(offline=False)
    assert status["refreshed"] is False and "unreachable" in status["error"]
    assert pipeline.stage_doe(offline=True)["refreshed"] is False


def test_evaluation_reports_doe_only_subset(frames):
    from fuelcast.domain.evaluation import summarize, walk_forward

    frame = frames["diesel"]
    bt = walk_forward(frame, models=["persistence"])
    doe_mask = pd.Series([i % 3 == 0 for i in range(len(bt))], index=bt.index)
    s = summarize(bt, doe_mask=doe_mask)
    assert set(s["subset"]) == {"all", "doe"}
    assert int(s.loc[s["subset"] == "doe", "n"].iloc[0]) == int(doe_mask.sum())
