"""Generate deterministic ticker snapshot files.

These snapshots are committed to the repo and loaded at runtime to avoid
scraping in production/CI.

Sources:
- S&P 500 constituents: Wikipedia table on List_of_S%26P_500_companies
- Nasdaq-100 constituents: Wikipedia table on Nasdaq-100
- ASX 300 proxy: Global X A300 (FTSE Australia 300) holdings list.
    (This is not guaranteed to exactly match S&P/ASX 300 constituents, but provides
    a practical, reproducible list of ~300 large/mid-cap ASX equities without
    relying on bot-protected sources.)

Run:
  C:/tmp/market-data-pipeline/.venv/Scripts/python.exe scripts/generate_ticker_snapshots.py
"""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional

import pandas as pd
import requests


ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT_DIR = ROOT / "src" / "data" / "ticker_lists" / "snapshots"

SP500_URL = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
NASDAQ100_URL = "https://en.wikipedia.org/wiki/Nasdaq-100"
GLOBALX_A300_URL = "https://www.globalxetfs.com.au/funds/a300/"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Connection": "keep-alive",
}


@dataclass(frozen=True)
class SnapshotRow:
    ticker: str
    name: str
    asset_type: str
    exchange: str
    country: str
    sector: str = ""
    industry: str = ""


_TICKER_RE = re.compile(r"^[A-Z0-9][A-Z0-9\-\.]{0,15}$")


def _fetch_text(url: str) -> str:
    resp = requests.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    return resp.text


def _as_str(v) -> str:
    if v is None:
        return ""
    return str(v).strip()


def _normalize_us_ticker(symbol: str) -> str:
    # Yahoo Finance uses '-' for share class tickers (e.g., BRK.B -> BRK-B)
    return symbol.strip().upper().replace(".", "-")


def _normalize_asx_ticker(symbol: str) -> str:
    symbol = symbol.strip().upper()
    if not symbol.endswith(".AX"):
        symbol = f"{symbol}.AX"
    return symbol


def _dedupe_preserve_order(rows: Iterable[SnapshotRow]) -> list[SnapshotRow]:
    seen: set[str] = set()
    out: list[SnapshotRow] = []
    for row in rows:
        if row.ticker in seen:
            continue
        seen.add(row.ticker)
        out.append(row)
    return out


def _write_csv(path: Path, rows: list[SnapshotRow]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["ticker", "name", "asset_type", "exchange", "country", "sector", "industry"],
        )
        writer.writeheader()
        for r in rows:
            writer.writerow(
                {
                    "ticker": r.ticker,
                    "name": r.name,
                    "asset_type": r.asset_type,
                    "exchange": r.exchange,
                    "country": r.country,
                    "sector": r.sector,
                    "industry": r.industry,
                }
            )


def _find_ticker_column(df: pd.DataFrame) -> Optional[str]:
    candidates = [
        "Code",
        "Ticker",
        "Symbol",
        "ASX code",
        "ASX Code",
    ]
    for c in candidates:
        if c in df.columns:
            return c

    # Heuristic: pick the column with the highest proportion of ticker-like strings.
    best_col = None
    best_score = 0.0
    for col in df.columns:
        series = df[col].astype(str).str.strip().str.upper()
        if series.empty:
            continue
        sample = series.head(500)
        matches = sample.apply(lambda s: bool(_TICKER_RE.match(s)))
        score = float(matches.mean())
        if score > best_score:
            best_score = score
            best_col = col

    return best_col if best_score >= 0.5 else None


def _find_name_column(df: pd.DataFrame) -> Optional[str]:
    candidates = ["Company", "Security", "Name"]
    for c in candidates:
        if c in df.columns:
            return c
    return None


def build_sp500() -> list[SnapshotRow]:
    html = _fetch_text(SP500_URL)
    df = pd.read_html(io.StringIO(html), attrs={"id": "constituents"})[0]

    rows: list[SnapshotRow] = []
    for _, r in df.iterrows():
        symbol = _normalize_us_ticker(str(r.get("Symbol", "")).strip())
        name = str(r.get("Security", "")).strip()
        sector = str(r.get("GICS Sector", "")).strip()
        industry = str(r.get("GICS Sub-Industry", "")).strip()

        if not symbol or symbol == "NAN" or not _TICKER_RE.match(symbol.replace("-", ".")):
            continue
        if not name:
            name = symbol

        rows.append(
            SnapshotRow(
                ticker=symbol,
                name=name,
                asset_type="stock",
                exchange="NYSE",  # index constituents span NYSE/NASDAQ; keep generic "NYSE" for legacy queries
                country="US",
                sector=sector,
                industry=industry,
            )
        )

    rows = _dedupe_preserve_order(rows)
    return sorted(rows, key=lambda x: x.ticker)


def build_nasdaq100() -> list[SnapshotRow]:
    html = _fetch_text(NASDAQ100_URL)
    tables = pd.read_html(io.StringIO(html))

    df = None
    for t in tables:
        if "Ticker" in t.columns and len(t) >= 90:
            df = t
            break

    if df is None:
        raise RuntimeError("Could not find Nasdaq-100 constituents table (Ticker column)")

    rows: list[SnapshotRow] = []
    for _, r in df.iterrows():
        symbol = _normalize_us_ticker(str(r.get("Ticker", "")).strip())
        name = str(r.get("Company", "")).strip()
        sector = str(r.get("ICB Industry[14]", "")).strip()
        industry = str(r.get("ICB Subsector[14]", "")).strip()

        if not symbol or symbol == "NAN":
            continue
        if not name:
            name = symbol

        rows.append(
            SnapshotRow(
                ticker=symbol,
                name=name,
                asset_type="stock",
                exchange="NASDAQ",
                country="US",
                sector=sector,
                industry=industry,
            )
        )

    rows = _dedupe_preserve_order(rows)
    return sorted(rows, key=lambda x: x.ticker)


def _extract_globalx_xlsx_url(html: str) -> str:
    """Extract the full holdings xlsx URL from Global X page HTML.

    The URL is embedded in Next.js data chunks as:
    "pcf":"https://files.globalxetfs.com.au/GXAU_A300_FULL_PCF_YYYYMMDD.xlsx"
    """
    # Look for the PCF (Portfolio Composition File) xlsx URL
    pattern = r'https://files\.globalxetfs\.com\.au/GXAU_A300_FULL_PCF_\d{8}\.xlsx'
    match = re.search(pattern, html)
    if match:
        return match.group(0)

    # Fallback: any xlsx URL from files.globalxetfs.com.au containing A300
    pattern2 = r'https://files\.globalxetfs\.com\.au/[^"\\s]*A300[^"\\s]*\.xlsx'
    match2 = re.search(pattern2, html)
    if match2:
        return match2.group(0)

    raise RuntimeError("Could not find Global X A300 xlsx URL in page HTML")


def _parse_bloomberg_ticker(bloomberg_ticker: str) -> Optional[str]:
    """Extract ASX ticker symbol from Bloomberg format.

    Bloomberg format: "CBA AT Equity" -> "CBA"
    Returns None if not a valid AU equity ticker.
    """
    if not bloomberg_ticker or not isinstance(bloomberg_ticker, str):
        return None

    parts = bloomberg_ticker.strip().split()
    if len(parts) < 2:
        return None

    symbol = parts[0].upper()
    # Validate it looks like a ticker (1-6 alphanumeric chars)
    if not symbol or not symbol.isalnum() or len(symbol) > 6:
        return None

    return symbol


def _find_excel_header_row(excel_bytes: bytes, marker_column: str = "Bloomberg Ticker", max_rows: int = 30) -> int:
    """Dynamically find the header row in an Excel file by searching for a marker column.

    Args:
        excel_bytes: Raw Excel file bytes
        marker_column: Column name to search for (case-insensitive)
        max_rows: Maximum rows to scan for the header

    Returns:
        Row index (0-based) where the header was found

    Raises:
        RuntimeError: If header row cannot be found
    """
    # Read without header to scan raw content
    df_raw = pd.read_excel(io.BytesIO(excel_bytes), header=None, nrows=max_rows)

    marker_lower = marker_column.lower()
    for row_idx in range(len(df_raw)):
        row_values = [str(v).lower().strip() for v in df_raw.iloc[row_idx].values if pd.notna(v)]
        if any(marker_lower in val for val in row_values):
            return row_idx

    raise RuntimeError(f"Could not find header row containing '{marker_column}' in first {max_rows} rows")


def build_asx300_proxy() -> list[SnapshotRow]:
    """Build ASX300 proxy list from Global X A300 ETF holdings xlsx file.

    The Global X Australia 300 ETF tracks FTSE Australia 300 index,
    providing a practical proxy for ASX300 constituents.
    """
    # Step 1: Fetch the page HTML to find the current xlsx URL
    html = _fetch_text(GLOBALX_A300_URL)
    xlsx_url = _extract_globalx_xlsx_url(html)
    print(f"  Found holdings file: {xlsx_url}")

    # Step 2: Download the xlsx file
    resp = requests.get(xlsx_url, headers=HEADERS, timeout=60)
    resp.raise_for_status()
    excel_bytes = resp.content

    # Step 3: Dynamically find the header row (handles format changes)
    header_row = _find_excel_header_row(excel_bytes, marker_column="Bloomberg Ticker")
    print(f"  Found header at row {header_row}")

    # Step 4: Parse the xlsx with the correct header row
    df = pd.read_excel(io.BytesIO(excel_bytes), skiprows=header_row)

    # Expected columns: '#', 'Component Name', 'ISIN', 'SEDOL', 'Bloomberg Ticker',
    #                   'Number of Shares', 'Local CCY', 'Local CCY Price',
    #                   'Market Value (Base CCY)', 'Weight', 'Sector', 'Country'

    if 'Bloomberg Ticker' not in df.columns:
        raise RuntimeError(f"Expected 'Bloomberg Ticker' column not found. Columns: {list(df.columns)}")

    rows: list[SnapshotRow] = []
    for _, r in df.iterrows():
        # Parse Bloomberg ticker format: "CBA AT Equity" -> "CBA"
        raw_ticker = _parse_bloomberg_ticker(str(r.get('Bloomberg Ticker', '')))
        if not raw_ticker:
            continue

        symbol = _normalize_asx_ticker(raw_ticker)
        name = _as_str(r.get('Component Name', '')) or raw_ticker
        sector = _as_str(r.get('Sector', ''))

        rows.append(
            SnapshotRow(
                ticker=symbol,
                name=name,
                asset_type="stock",
                exchange="ASX",
                country="AU",
                sector=sector,
                industry="",
            )
        )

    rows = _dedupe_preserve_order(rows)
    if len(rows) < 280:
        raise RuntimeError(f"ASX300 proxy too small ({len(rows)} rows) — source may have changed")

    print(f"  Parsed {len(rows)} ASX holdings")
    return sorted(rows, key=lambda x: x.ticker)


def main() -> None:
    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)

    sp500 = build_sp500()
    ndx = build_nasdaq100()
    asx300 = build_asx300_proxy()

    _write_csv(SNAPSHOT_DIR / "sp500.csv", sp500)
    _write_csv(SNAPSHOT_DIR / "nasdaq100.csv", ndx)
    _write_csv(SNAPSHOT_DIR / "asx300.csv", asx300)

    print(f"Wrote {len(sp500)} S&P 500 rows -> {SNAPSHOT_DIR / 'sp500.csv'}")
    print(f"Wrote {len(ndx)} Nasdaq-100 rows -> {SNAPSHOT_DIR / 'nasdaq100.csv'}")
    print(f"Wrote {len(asx300)} ASX300 proxy rows -> {SNAPSHOT_DIR / 'asx300.csv'}")


if __name__ == "__main__":
    main()
