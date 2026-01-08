import logging
import asyncio
import httpx
from typing import Optional, Dict
from datetime import datetime, timedelta
import os

from .models import MarketData

logger = logging.getLogger(__name__)

# Finnhub API (Primary - 60 req/min)
FINNHUB_API_KEY = os.getenv("FINNHUB_API_KEY", "d39khe9r01qoho9g8ib0d39khe9r01qoho9g8ibg")
FINNHUB_BASE_URL = "https://finnhub.io/api/v1"

# Simple in-memory cache
_cache: Dict[str, tuple] = {}  # {ticker: (MarketData, timestamp)}
CACHE_TTL = timedelta(minutes=1)


class MarketDataService:
    def __init__(self, finnhub_key: str = None):
        self.finnhub_key = finnhub_key or FINNHUB_API_KEY
    
    async def get_market_data(self, ticker: str) -> MarketData:
        """Fetch market data. Tries Finnhub first, falls back to yfinance."""
        
        # Check cache
        if ticker in _cache:
            data, ts = _cache[ticker]
            if datetime.now() - ts < CACHE_TTL:
                logger.debug(f"Cache hit for {ticker}")
                return data
        
        # Try Finnhub first
        try:
            data = await self._fetch_finnhub(ticker)
            if data and data.price > 0:
                _cache[ticker] = (data, datetime.now())
                return data
        except Exception as e:
            logger.warning(f"Finnhub failed for {ticker}: {e}")
        
        # Fallback to yfinance
        try:
            data = await self._fetch_yfinance(ticker)
            if data:
                _cache[ticker] = (data, datetime.now())
                return data
        except Exception as e:
            logger.warning(f"yfinance failed for {ticker}: {e}")
        
        return MarketData(price=0.0)

    async def _fetch_finnhub(self, ticker: str) -> Optional[MarketData]:
        """Fetch from Finnhub API."""
        async with httpx.AsyncClient() as client:
            # Get quote
            resp = await client.get(
                f"{FINNHUB_BASE_URL}/quote",
                params={"symbol": ticker, "token": self.finnhub_key},
                timeout=10.0
            )
            resp.raise_for_status()
            data = resp.json()
            
            if data.get("c", 0) == 0:
                return None
            
            current = float(data["c"])  # Current price
            open_price = float(data["o"])  # Open
            high = float(data["h"])
            low = float(data["l"])
            prev_close = float(data["pc"])
            
            # Calculate simple metrics
            # VWAP approximation: (H+L+C)/3 vs current
            typical = (high + low + current) / 3
            vwap_pct = ((current - typical) / typical) * 100 if typical else 0
            
            # ATR approximation from single day (H-L as % of price)
            day_range = high - low
            atr_pct = (day_range / current) * 100 if current else 0
            
            return MarketData(
                price=current,
                vwap_pct=vwap_pct,
                atr_pct=atr_pct
            )

    async def _fetch_yfinance(self, ticker: str) -> Optional[MarketData]:
        """Fallback to yfinance."""
        import yfinance as yf
        import pandas as pd
        
        loop = asyncio.get_running_loop()
        
        def fetch():
            df = yf.download(ticker, period="5d", interval="1d", progress=False)
            if df.empty:
                return None
            
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            df = df.loc[:, ~df.columns.duplicated()]
            
            current = float(df['Close'].iloc[-1])
            
            # ATR from 5 days
            high = df['High']
            low = df['Low']
            close = df['Close']
            tr = pd.concat([
                high - low,
                (high - close.shift(1)).abs(),
                (low - close.shift(1)).abs()
            ], axis=1).max(axis=1)
            atr = tr.mean()
            atr_pct = (atr / current) * 100
            
            # VWAP proxy (distance from 5d avg)
            avg = close.mean()
            vwap_pct = ((current - avg) / avg) * 100
            
            return MarketData(price=current, vwap_pct=vwap_pct, atr_pct=atr_pct)
        
        return await loop.run_in_executor(None, fetch)
