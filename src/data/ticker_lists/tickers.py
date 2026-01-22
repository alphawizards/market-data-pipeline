"""Ticker lists for US and AU markets.

This module includes a curated baseline list plus larger, deterministic
"snapshot" lists for major indices (committed under snapshots/).
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Dict, List, NamedTuple, Optional


def _module_path(*parts: str) -> Path:
    return Path(__file__).resolve().parent.joinpath(*parts)


def _load_snapshot_csv(filename: str) -> List["TickerInfo"]:
    path = _module_path("snapshots", filename)
    if not path.exists():
        return []

    out: list[TickerInfo] = []
    with path.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            out.append(
                TickerInfo(
                    row.get("ticker", ""),
                    row.get("name", ""),
                    row.get("asset_type", ""),
                    row.get("exchange", ""),
                    row.get("country", ""),
                    row.get("sector", "") or "",
                    row.get("industry", "") or "",
                )
            )
    return out


def _dedupe_by_symbol(tickers: List["TickerInfo"]) -> List["TickerInfo"]:
    seen: set[str] = set()
    out: list[TickerInfo] = []
    for t in tickers:
        if t.ticker in seen:
            continue
        seen.add(t.ticker)
        out.append(t)
    return out


class TickerInfo(NamedTuple):
    ticker: str
    name: str
    asset_type: str
    exchange: str
    country: str
    sector: str = ""
    industry: str = ""


US_STOCKS_NYSE = [
    # NYSE-listed stocks (excluding those primarily traded on NASDAQ)
    TickerInfo("JPM", "JPMorgan Chase & Co.", "stock", "NYSE", "US", "Financials", "Banking"),
    TickerInfo("V", "Visa Inc.", "stock", "NYSE", "US", "Financials", "Payment Processing"),
    TickerInfo("JNJ", "Johnson & Johnson", "stock", "NYSE", "US", "Healthcare", "Pharmaceuticals"),
    TickerInfo("WMT", "Walmart Inc.", "stock", "NYSE", "US", "Consumer Staples", "Retail"),
    TickerInfo("PG", "Procter & Gamble Co.", "stock", "NYSE", "US", "Consumer Staples", "Household Products"),
    TickerInfo("MA", "Mastercard Inc.", "stock", "NYSE", "US", "Financials", "Payment Processing"),
    TickerInfo("UNH", "UnitedHealth Group Inc.", "stock", "NYSE", "US", "Healthcare", "Health Insurance"),
    TickerInfo("HD", "Home Depot Inc.", "stock", "NYSE", "US", "Consumer Discretionary", "Home Improvement"),
    TickerInfo("DIS", "Walt Disney Co.", "stock", "NYSE", "US", "Communication Services", "Entertainment"),
    TickerInfo("BAC", "Bank of America Corp.", "stock", "NYSE", "US", "Financials", "Banking"),
    TickerInfo("PFE", "Pfizer Inc.", "stock", "NYSE", "US", "Healthcare", "Pharmaceuticals"),
    TickerInfo("TMO", "Thermo Fisher Scientific Inc.", "stock", "NYSE", "US", "Healthcare", "Life Sciences"),
    TickerInfo("COST", "Costco Wholesale Corp.", "stock", "NYSE", "US", "Consumer Staples", "Retail"),
    TickerInfo("ABBV", "AbbVie Inc.", "stock", "NYSE", "US", "Healthcare", "Pharmaceuticals"),
    TickerInfo("ACN", "Accenture plc", "stock", "NYSE", "US", "Technology", "Consulting"),
    TickerInfo("PEP", "PepsiCo Inc.", "stock", "NYSE", "US", "Consumer Staples", "Beverages"),
    TickerInfo("MRK", "Merck & Co. Inc.", "stock", "NYSE", "US", "Healthcare", "Pharmaceuticals"),
    TickerInfo("ABT", "Abbott Laboratories", "stock", "NYSE", "US", "Healthcare", "Medical Devices"),
    TickerInfo("DHR", "Danaher Corporation", "stock", "NYSE", "US", "Healthcare", "Life Sciences"),
    TickerInfo("NKE", "Nike Inc.", "stock", "NYSE", "US", "Consumer Discretionary", "Apparel"),
    TickerInfo("PM", "Philip Morris International Inc.", "stock", "NYSE", "US", "Consumer Staples", "Tobacco"),
    TickerInfo("KO", "Coca-Cola Co.", "stock", "NYSE", "US", "Consumer Staples", "Beverages"),
    TickerInfo("SPGI", "S&P Global Inc.", "stock", "NYSE", "US", "Financials", "Ratings Agency"),
    TickerInfo("COP", "ConocoPhillips", "stock", "NYSE", "US", "Energy", "Oil & Gas"),
    TickerInfo("LOW", "Lowe's Companies Inc.", "stock", "NYSE", "US", "Consumer Discretionary", "Home Improvement"),
    TickerInfo("UPS", "United Parcel Service Inc.", "stock", "NYSE", "US", "Industrials", "Logistics"),
    TickerInfo("MS", "Morgan Stanley", "stock", "NYSE", "US", "Financials", "Investment Banking"),
    TickerInfo("GS", "Goldman Sachs Group Inc.", "stock", "NYSE", "US", "Financials", "Investment Banking"),
    TickerInfo("CAT", "Caterpillar Inc.", "stock", "NYSE", "US", "Industrials", "Heavy Equipment"),
    TickerInfo("BA", "Boeing Co.", "stock", "NYSE", "US", "Industrials", "Aerospace"),
]


US_STOCKS_NASDAQ = [
    TickerInfo("AAPL", "Apple Inc.", "stock", "NASDAQ", "US", "Technology", "Consumer Electronics"),
    TickerInfo("MSFT", "Microsoft Corporation", "stock", "NASDAQ", "US", "Technology", "Software"),
    TickerInfo("AMZN", "Amazon.com Inc.", "stock", "NASDAQ", "US", "Consumer Discretionary", "E-Commerce"),
    TickerInfo("NVDA", "NVIDIA Corporation", "stock", "NASDAQ", "US", "Technology", "Semiconductors"),
    TickerInfo("GOOGL", "Alphabet Inc.", "stock", "NASDAQ", "US", "Technology", "Internet Services"),
    TickerInfo("GOOG", "Alphabet Inc.", "stock", "NASDAQ", "US", "Technology", "Internet Services"),
    TickerInfo("META", "Meta Platforms Inc.", "stock", "NASDAQ", "US", "Technology", "Social Media"),
    TickerInfo("TSLA", "Tesla Inc.", "stock", "NASDAQ", "US", "Consumer Discretionary", "Automotive"),
    TickerInfo("BRK-B", "Berkshire Hathaway Inc.", "stock", "NASDAQ", "US", "Financials", "Conglomerate"),
    TickerInfo("ADBE", "Adobe Inc.", "stock", "NASDAQ", "US", "Technology", "Software"),
    TickerInfo("CRM", "Salesforce Inc.", "stock", "NASDAQ", "US", "Technology", "Cloud Computing"),
    TickerInfo("NFLX", "Netflix Inc.", "stock", "NASDAQ", "US", "Communication Services", "Streaming"),
    TickerInfo("AMD", "Advanced Micro Devices Inc.", "stock", "NASDAQ", "US", "Technology", "Semiconductors"),
    TickerInfo("INTC", "Intel Corporation", "stock", "NASDAQ", "US", "Technology", "Semiconductors"),
    TickerInfo("CSCO", "Cisco Systems Inc.", "stock", "NASDAQ", "US", "Technology", "Networking"),
    TickerInfo("ORCL", "Oracle Corporation", "stock", "NASDAQ", "US", "Technology", "Software"),
    TickerInfo("NOW", "ServiceNow Inc.", "stock", "NASDAQ", "US", "Technology", "Software"),
    TickerInfo("INTU", "Intuit Inc.", "stock", "NASDAQ", "US", "Technology", "Software"),
    TickerInfo("AVGO", "Broadcom Inc.", "stock", "NASDAQ", "US", "Technology", "Semiconductors"),
    TickerInfo("TXN", "Texas Instruments Inc.", "stock", "NASDAQ", "US", "Technology", "Semiconductors"),
    TickerInfo("QCOM", "Qualcomm Inc.", "stock", "NASDAQ", "US", "Technology", "Semiconductors"),
    TickerInfo("AMAT", "Applied Materials Inc.", "stock", "NASDAQ", "US", "Technology", "Semiconductors"),
    TickerInfo("MU", "Micron Technology Inc.", "stock", "NASDAQ", "US", "Technology", "Semiconductors"),
    TickerInfo("LRCX", "Lam Research Corporation", "stock", "NASDAQ", "US", "Technology", "Semiconductors"),
    TickerInfo("KLAC", "KLA Corporation", "stock", "NASDAQ", "US", "Technology", "Semiconductors"),
    TickerInfo("SNPS", "Synopsys Inc.", "stock", "NASDAQ", "US", "Technology", "Software"),
    TickerInfo("CDNS", "Cadence Design Systems Inc.", "stock", "NASDAQ", "US", "Technology", "Software"),
    TickerInfo("MRVL", "Marvell Technology Inc.", "stock", "NASDAQ", "US", "Technology", "Semiconductors"),
    TickerInfo("NXPI", "NXP Semiconductors NV", "stock", "NASDAQ", "US", "Technology", "Semiconductors"),
    TickerInfo("ON", "ON Semiconductor Corporation", "stock", "NASDAQ", "US", "Technology", "Semiconductors"),
    TickerInfo("MPWR", "Monolithic Power Systems Inc.", "stock", "NASDAQ", "US", "Technology", "Semiconductors"),
    TickerInfo("FSLR", "First Solar Inc.", "stock", "NASDAQ", "US", "Technology", "Solar"),
    TickerInfo("PANW", "Palo Alto Networks Inc.", "stock", "NASDAQ", "US", "Technology", "Cybersecurity"),
    TickerInfo("CRWD", "CrowdStrike Holdings Inc.", "stock", "NASDAQ", "US", "Technology", "Cybersecurity"),
    TickerInfo("ZS", "Zscaler Inc.", "stock", "NASDAQ", "US", "Technology", "Cybersecurity"),
    TickerInfo("OKTA", "Okta Inc.", "stock", "NASDAQ", "US", "Technology", "Identity Management"),
    TickerInfo("DDOG", "Datadog Inc.", "stock", "NASDAQ", "US", "Technology", "Monitoring"),
    TickerInfo("SNOW", "Snowflake Inc.", "stock", "NASDAQ", "US", "Technology", "Cloud Computing"),
    TickerInfo("MDB", "MongoDB Inc.", "stock", "NASDAQ", "US", "Technology", "Databases"),
    TickerInfo("ESTC", "Elastic N.V.", "stock", "NASDAQ", "US", "Technology", "Search"),
    TickerInfo("SPLK", "Splunk Inc.", "stock", "NASDAQ", "US", "Technology", "Monitoring"),
    TickerInfo("WDAY", "Workday Inc.", "stock", "NASDAQ", "US", "Technology", "Software"),
    TickerInfo("TEAM", "Atlassian Corporation", "stock", "NASDAQ", "US", "Technology", "Software"),
    TickerInfo("SHOP", "Shopify Inc.", "stock", "NASDAQ", "US", "Technology", "E-Commerce"),
    TickerInfo("SQ", "Block Inc.", "stock", "NASDAQ", "US", "Financials", "Payment Processing"),
    TickerInfo("COIN", "Coinbase Global Inc.", "stock", "NASDAQ", "US", "Financials", "Cryptocurrency"),
    TickerInfo("HOOD", "Robinhood Markets Inc.", "stock", "NASDAQ", "US", "Financials", "Trading"),
]


# Deterministic snapshots (committed files; generated by scripts/generate_ticker_snapshots.py)
SP500_CONSTITUENTS = _load_snapshot_csv("sp500.csv")
NASDAQ100_CONSTITUENTS = _load_snapshot_csv("nasdaq100.csv")
ASX300_CONSTITUENTS = _load_snapshot_csv("asx300.csv")


AU_STOCKS_ASX = [
    # Australian stocks require .AX suffix for yfinance
    TickerInfo("CBA.AX", "Commonwealth Bank of Australia", "stock", "ASX", "AU", "Financials", "Banking"),
    TickerInfo("CSL.AX", "CSL Limited", "stock", "ASX", "AU", "Healthcare", "Biotechnology"),
    TickerInfo("BHP.AX", "BHP Group Limited", "stock", "ASX", "AU", "Materials", "Mining"),
    TickerInfo("WBC.AX", "Westpac Banking Corporation", "stock", "ASX", "AU", "Financials", "Banking"),
    TickerInfo("NAB.AX", "National Australia Bank Limited", "stock", "ASX", "AU", "Financials", "Banking"),
    TickerInfo("ANZ.AX", "Australia and New Zealand Banking Group", "stock", "ASX", "AU", "Financials", "Banking"),
    TickerInfo("MQG.AX", "Macquarie Group Limited", "stock", "ASX", "AU", "Financials", "Financial Services"),
    TickerInfo("WES.AX", "Wesfarmers Limited", "stock", "ASX", "AU", "Consumer Discretionary", "Retail"),
    TickerInfo("WOW.AX", "Woolworths Group Limited", "stock", "ASX", "AU", "Consumer Staples", "Retail"),
    TickerInfo("TLS.AX", "Telstra Group Limited", "stock", "ASX", "AU", "Communication Services", "Telecommunications"),
    TickerInfo("RIO.AX", "Rio Tinto Limited", "stock", "ASX", "AU", "Materials", "Mining"),
    TickerInfo("FMG.AX", "Fortescue Limited", "stock", "ASX", "AU", "Materials", "Mining"),
    TickerInfo("QBE.AX", "QBE Insurance Group Limited", "stock", "ASX", "AU", "Financials", "Insurance"),
    TickerInfo("SUN.AX", "Suncorp Group Limited", "stock", "ASX", "AU", "Financials", "Insurance"),
    TickerInfo("IAG.AX", "Insurance Australia Group Limited", "stock", "ASX", "AU", "Financials", "Insurance"),
    TickerInfo("ALL.AX", "Aristocrat Leisure Limited", "stock", "ASX", "AU", "Consumer Discretionary", "Gaming"),
    TickerInfo("CPU.AX", "Computershare Limited", "stock", "ASX", "AU", "Financials", "Financial Services"),
    TickerInfo("CXO.AX", "Core Lithium Limited", "stock", "ASX", "AU", "Materials", "Mining"),
    TickerInfo("MIN.AX", "Mineral Resources Limited", "stock", "ASX", "AU", "Materials", "Mining"),
    TickerInfo("NST.AX", "Northern Star Resources Limited", "stock", "ASX", "AU", "Materials", "Mining"),
    TickerInfo("PDN.AX", "Paladin Energy Limited", "stock", "ASX", "AU", "Energy", "Uranium"),
    TickerInfo("PLS.AX", "Pilbara Minerals Limited", "stock", "ASX", "AU", "Materials", "Mining"),
    TickerInfo("IGO.AX", "IGO Limited", "stock", "ASX", "AU", "Materials", "Mining"),
    TickerInfo("SRG.AX", "SRG Global Limited", "stock", "ASX", "AU", "Industrials", "Infrastructure"),
    TickerInfo("360.AX", "Life360 Inc.", "stock", "ASX", "AU", "Technology", "Software"),
    TickerInfo("XRO.AX", "Xero Limited", "stock", "ASX", "AU", "Technology", "Software"),
    TickerInfo("WTC.AX", "WiseTech Global Limited", "stock", "ASX", "AU", "Technology", "Software"),
    TickerInfo("CAR.AX", "Carsales.com Limited", "stock", "ASX", "AU", "Communication Services", "Media"),
    TickerInfo("REA.AX", "REA Group Limited", "stock", "ASX", "AU", "Communication Services", "Media"),
    TickerInfo("SEK.AX", "SEEK Limited", "stock", "ASX", "AU", "Communication Services", "HR Tech"),
    TickerInfo("JDO.AX", "Judo Capital Holdings Limited", "stock", "ASX", "AU", "Financials", "Banking"),
    TickerInfo("PPH.AX", "Pushpay Holdings Limited", "stock", "ASX", "AU", "Technology", "Payments"),
]


US_ETFS = [
    TickerInfo("SPY", "SPDR S&P 500 ETF Trust", "etf", "NYSE", "US", "Index", "S&P 500"),
    TickerInfo("QQQ", "Invesco QQQ Trust", "etf", "NASDAQ", "US", "Index", "NASDAQ 100"),
    TickerInfo("IWM", "iShares Russell 2000 ETF", "etf", "NYSE", "US", "Index", "Russell 2000"),
    TickerInfo("VTI", "Vanguard Total Stock Market ETF", "etf", "NYSE", "US", "Index", "Total Market"),
    TickerInfo("VOO", "Vanguard S&P 500 ETF", "etf", "NYSE", "US", "Index", "S&P 500"),
    TickerInfo("VEA", "Vanguard FTSE Developed Markets ETF", "etf", "NYSE", "US", "Index", "Developed Markets"),
    TickerInfo("VWO", "Vanguard FTSE Emerging Markets ETF", "etf", "NYSE", "US", "Index", "Emerging Markets"),
    TickerInfo("VGK", "Vanguard FTSE Europe ETF", "etf", "NYSE", "US", "Index", "Europe"),
    TickerInfo("VXUS", "Vanguard Total International Stock ETF", "etf", "NYSE", "US", "Index", "International"),
    TickerInfo("BND", "Vanguard Total Bond Market ETF", "etf", "NYSE", "US", "Fixed Income", "US Bonds"),
    TickerInfo("AGG", "iShares Core U.S. Aggregate Bond ETF", "etf", "NYSE", "US", "Fixed Income", "US Bonds"),
    TickerInfo("TLT", "iShares 20+ Year Treasury Bond ETF", "etf", "NASDAQ", "US", "Fixed Income", "Treasury Bonds"),
    TickerInfo("HYG", "iShares High Yield Corporate Bond ETF", "etf", "NYSE", "US", "Fixed Income", "High Yield"),
    TickerInfo("LQD", "iShares iBoxx $ Investment Grade Corporate Bond ETF", "etf", "NYSE", "US", "Fixed Income", "Investment Grade"),
    TickerInfo("GLD", "SPDR Gold Shares", "etf", "NYSE", "US", "Commodities", "Gold"),
    TickerInfo("IAU", "iShares Gold Trust", "etf", "NYSE", "US", "Commodities", "Gold"),
    TickerInfo("SLV", "iShares Silver Trust", "etf", "NYSE", "US", "Commodities", "Silver"),
    TickerInfo("USO", "United States Oil Fund", "etf", "NYSE", "US", "Commodities", "Oil"),
    TickerInfo("UNG", "United States Natural Gas Fund", "etf", "NYSE", "US", "Commodities", "Natural Gas"),
    TickerInfo("DBC", "Invesco DB Commodity Index Tracking Fund", "etf", "NYSE", "US", "Commodities", "Commodities Index"),
    TickerInfo("ARKK", "ARK Innovation ETF", "etf", "NYSE", "US", "Thematic", "Innovation"),
    TickerInfo("ARKW", "ARK Next Generation Internet ETF", "etf", "NYSE", "US", "Thematic", "Internet"),
    TickerInfo("XLF", "Financial Select Sector SPDR Fund", "etf", "NYSE", "US", "Sector", "Financials"),
    TickerInfo("XLK", "Technology Select Sector SPDR Fund", "etf", "NYSE", "US", "Sector", "Technology"),
    TickerInfo("XLE", "Energy Select Sector SPDR Fund", "etf", "NYSE", "US", "Sector", "Energy"),
    TickerInfo("XLV", "Health Care Select Sector SPDR Fund", "etf", "NYSE", "US", "Sector", "Healthcare"),
    TickerInfo("XLI", "Industrial Select Sector SPDR Fund", "etf", "NYSE", "US", "Sector", "Industrials"),
    TickerInfo("XLP", "Consumer Staples Select Sector SPDR Fund", "etf", "NYSE", "US", "Sector", "Consumer Staples"),
    TickerInfo("XLY", "Consumer Discretionary Select Sector SPDR Fund", "etf", "NYSE", "US", "Sector", "Consumer Discretionary"),
    TickerInfo("XLU", "Utilities Select Sector SPDR Fund", "etf", "NYSE", "US", "Sector", "Utilities"),
    TickerInfo("XLB", "Materials Select Sector SPDR Fund", "etf", "NYSE", "US", "Sector", "Materials"),
    TickerInfo("XLRE", "Real Estate Select Sector SPDR Fund", "etf", "NYSE", "US", "Sector", "Real Estate"),
]


AU_ETFS = [
    # Australian ETFs require .AX suffix for yfinance
    TickerInfo("STW.AX", "SPDR S&P/ASX 200 Fund", "etf", "ASX", "AU", "Index", "ASX 200"),
    TickerInfo("IVV.AX", "iShares Core S&P/ASX 200 ETF", "etf", "ASX", "AU", "Index", "ASX 200"),
    TickerInfo("VAS.AX", "Vanguard Australian Shares Index ETF", "etf", "ASX", "AU", "Index", "ASX 300"),
    TickerInfo("VGS.AX", "Vanguard MSCI Index International Shares ETF", "etf", "ASX", "AU", "Index", "International"),
    TickerInfo("VEU.AX", "Vanguard All-World ex-US Shares ETF", "etf", "ASX", "AU", "Index", "Global ex-US"),
    TickerInfo("VAP.AX", "Vanguard Australian Property Securities Index ETF", "etf", "ASX", "AU", "Real Estate", "Australian REITs"),
    TickerInfo("VGB.AX", "Vanguard Australian Government Bond Index ETF", "etf", "ASX", "AU", "Fixed Income", "AU Government Bonds"),
    TickerInfo("VCF.AX", "Vanguard Australian Fixed Interest Index ETF", "etf", "ASX", "AU", "Fixed Income", "AU Fixed Interest"),
    TickerInfo("VDM.AX", "Vanguard MSCI European Small Companies Index ETF", "etf", "ASX", "AU", "Index", "European Small Cap"),
    TickerInfo("VGAD.AX", "Vanguard MSCI Index International Shares ETF (Hedged)", "etf", "ASX", "AU", "Index", "International Hedged"),
    TickerInfo("IEM.AX", "iShares MSCI Emerging Markets ETF", "etf", "ASX", "AU", "Index", "Emerging Markets"),
    TickerInfo("IEU.AX", "iShares Europe ETF", "etf", "ASX", "AU", "Index", "Europe"),
    TickerInfo("IJR.AX", "iShares S&P Small-Cap ETF", "etf", "ASX", "AU", "Index", "Small Cap"),
    TickerInfo("IJH.AX", "iShares S&P Mid-Cap ETF", "etf", "ASX", "AU", "Index", "Mid Cap"),
]


COMMODITIES = [
    TickerInfo("GC=F", "Gold Futures", "commodity", "COMEX", "US", "Metals", "Gold"),
    TickerInfo("SI=F", "Silver Futures", "commodity", "COMEX", "US", "Metals", "Silver"),
    TickerInfo("CL=F", "Crude Oil Futures", "commodity", "NYMEX", "US", "Energy", "Oil"),
    TickerInfo("NG=F", "Natural Gas Futures", "commodity", "NYMEX", "US", "Energy", "Natural Gas"),
    TickerInfo("HG=F", "Copper Futures", "commodity", "COMEX", "US", "Metals", "Copper"),
    TickerInfo("PL=F", "Platinum Futures", "commodity", "NYMEX", "US", "Metals", "Platinum"),
    TickerInfo("PA=F", "Palladium Futures", "commodity", "NYMEX", "US", "Metals", "Palladium"),
    TickerInfo("ZC=F", "Corn Futures", "commodity", "CBOT", "US", "Agriculture", "Corn"),
    TickerInfo("ZS=F", "Soybeans Futures", "commodity", "CBOT", "US", "Agriculture", "Soybeans"),
    TickerInfo("ZW=F", "Wheat Futures", "commodity", "CBOT", "US", "Agriculture", "Wheat"),
    TickerInfo("KC=F", "Coffee Futures", "commodity", "ICE", "US", "Agriculture", "Coffee"),
    TickerInfo("SB=F", "Sugar Futures", "commodity", "ICE", "US", "Agriculture", "Sugar"),
    TickerInfo("CT=F", "Cotton Futures", "commodity", "ICE", "US", "Agriculture", "Cotton"),
    TickerInfo("HO=F", "Heating Oil Futures", "commodity", "NYMEX", "US", "Energy", "Heating Oil"),
    TickerInfo("RB=F", "RBOB Gasoline Futures", "commodity", "NYMEX", "US", "Energy", "Gasoline"),
]


def get_all_tickers() -> List[TickerInfo]:
    all_tickers = (
        list(SP500_CONSTITUENTS)
        + list(NASDAQ100_CONSTITUENTS)
        + list(ASX300_CONSTITUENTS)
        + list(US_STOCKS_NYSE)
        + list(US_STOCKS_NASDAQ)
        + list(AU_STOCKS_ASX)
        + list(US_ETFS)
        + list(AU_ETFS)
        + list(COMMODITIES)
    )
    return _dedupe_by_symbol(all_tickers)


def get_tickers_by_type(asset_type: str) -> List[TickerInfo]:
    return [t for t in get_all_tickers() if t.asset_type == asset_type]


def get_tickers_by_country(country: str) -> List[TickerInfo]:
    return [t for t in get_all_tickers() if t.country == country]


def get_tickers_by_exchange(exchange: str) -> List[TickerInfo]:
    return [t for t in get_all_tickers() if t.exchange == exchange]


def get_ticker_symbols() -> List[str]:
    return [t.ticker for t in get_all_tickers()]


if __name__ == "__main__":
    all_tickers = get_all_tickers()
    print(f"Total tickers: {len(all_tickers)}")
    print(f"US Stocks: {len(get_tickers_by_type('stock')) - len(get_tickers_by_country('AU'))}")
    print(f"AU Stocks: {len(get_tickers_by_country('AU'))}")
    print(f"ETFs: {len(get_tickers_by_type('etf'))}")
    print(f"Commodities: {len(get_tickers_by_type('commodity'))}")
