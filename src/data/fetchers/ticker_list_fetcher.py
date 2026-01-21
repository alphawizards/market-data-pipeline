"""Ticker list fetcher for obtaining comprehensive ticker lists."""

import asyncio
import logging
from typing import Dict, List, Optional

import aiohttp
import pandas as pd
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


class TickerListFetcher:
    def __init__(self):
        self.session: Optional[aiohttp.ClientSession] = None

    async def _get_session(self) -> aiohttp.ClientSession:
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession(
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                }
            )
        return self.session

    async def close(self):
        if self.session and not self.session.closed:
            await self.session.close()

    async def fetch_nasdaq_listed(self) -> List[Dict]:
        """Fetch ticker list from NASDAQ Trader."""
        url = "https://www.nasdaqtrader.com/dynamic/symdir/nasdaqlisted.txt"
        
        try:
            session = await self._get_session()
            async with session.get(url) as response:
                text = await response.text()
            
            lines = text.strip().split("\n")
            tickers = []
            for line in lines[1:]:
                if line and "Symbol" not in line:
                    parts = line.split("|")
                    if len(parts) >= 2:
                        tickers.append({
                            "ticker": parts[0],
                            "name": parts[1] if len(parts) > 1 else None,
                            "exchange": "NASDAQ",
                            "category": parts[2] if len(parts) > 2 else None,
                        })
            
            logger.info(f"Fetched {len(tickers)} NASDAQ listed tickers")
            return tickers
        except Exception as e:
            logger.error(f"Error fetching NASDAQ list: {e}")
            return []

    async def fetch_nyse_listed(self) -> List[Dict]:
        """Fetch ticker list from NYSE (via alternative source)."""
        url = "https://datahub.io/core/nyse-other-listings/r/nyse-listed.csv"
        
        try:
            session = await self._get_session()
            async with session.get(url) as response:
                text = await response.text()
            
            import io
            df = pd.read_csv(io.StringIO(text))
            tickers = df.to_dict("records")
            
            logger.info(f"Fetched {len(tickers)} NYSE listed tickers")
            return tickers
        except Exception as e:
            logger.error(f"Error fetching NYSE list: {e}")
            return []

    async def fetch_asx_listed(self) -> List[Dict]:
        """Fetch ticker list for ASX from marketindex.com.au."""
        url = "https://www.marketindex.com.au/asx-listed-companies"
        
        try:
            session = await self._get_session()
            async with session.get(url) as response:
                html = await response.text()
            
            soup = BeautifulSoup(html, "lxml")
            table = soup.find("table", {"id": "asxListed"})
            
            tickers = []
            if table:
                rows = table.find_all("tr")
                for row in rows[1:]:
                    cols = row.find_all("td")
                    if len(cols) >= 2:
                        ticker = cols[0].get_text(strip=True)
                        name = cols[1].get_text(strip=True)
                        if ticker and name:
                            tickers.append({
                                "ticker": ticker,
                                "name": name,
                                "exchange": "ASX",
                            })
            
            logger.info(f"Fetched {len(tickers)} ASX listed tickers")
            return tickers
        except Exception as e:
            logger.error(f"Error fetching ASX list: {e}")
            return []

    async def fetch_all_us_tickers(self) -> List[Dict]:
        """Fetch all US tickers from multiple sources."""
        nasdaq, nyse = await asyncio.gather(
            self.fetch_nasdaq_listed(),
            self.fetch_nyse_listed(),
        )

        all_tickers = nasdaq + nyse
        unique = {t["ticker"]: t for t in all_tickers}.values()
        
        logger.info(f"Total unique US tickers: {len(unique)}")
        return list(unique)

    async def fetch_all_au_tickers(self) -> List[Dict]:
        """Fetch all Australian tickers."""
        return await self.fetch_asx_listed()
