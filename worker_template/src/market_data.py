import logging
import asyncio
from typing import Optional, Dict
from datetime import datetime
import pandas as pd
import numpy as np
import yfinance as yf
from .models import MarketData

logger = logging.getLogger(__name__)

class MarketDataService:
    def __init__(self):
        pass

    async def get_market_data(self, ticker: str) -> MarketData:
        """
        Fetch market data using yfinance.
        """
        try:
            loop = asyncio.get_running_loop()
            metrics = await loop.run_in_executor(None, self._fetch_metrics, ticker)
            
            if not metrics:
                return MarketData(price=0.0)

            return MarketData(
                price=metrics.get('price', 0.0),
                vwap_pct=metrics.get('vwap_pct'),
                atr_pct=metrics.get('atr_pct'),
                iv_pct=None, # Not available in basic yfinance
                delta=None, # Not available
                vega=None   # Not available
            )
        except Exception as e:
            logger.error(f"Error fetching data for {ticker}: {e}")
            return MarketData(price=0.0)

    def _fetch_metrics(self, ticker: str) -> Optional[Dict]:
        try:
            # Fetch 1mo of data for ATR/VWAP
            df = yf.download(ticker, period="1mo", interval="1d", auto_adjust=True, progress=False)
            if df.empty:
                return None
                
            # Handle MultiIndex if present
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            df = df.loc[:, ~df.columns.duplicated()]

            current_price = float(df['Close'].iloc[-1])
            
            # ATR (14)
            high = df['High']
            low = df['Low']
            close = df['Close']
            close_prev = close.shift(1)
            
            tr1 = high - low
            tr2 = (high - close_prev).abs()
            tr3 = (low - close_prev).abs()
            tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
            atr = tr.rolling(window=14).mean().iloc[-1]
            atr_pct = (atr / current_price) * 100
            
            # VWAP (Approximation based on last day)
            # For daily data, VWAP is just Typical Price if we don't have intraday
            # Using 1mo average vs current price as a proxy for "Trend vs VWAP" style indicator if we lack intraday
            # But let's try to get intraday for the last day? 
            # yfinance 1d interval doesn't give intraday VWAP. 
            # We'll stick to a simple proxy or just omit if no intraday.
            # Let's use simple distance from 20SMA as a "VWAP-like" mean reversion metric for now
            sma20 = close.rolling(window=20).mean().iloc[-1]
            vwap_pct = ((current_price - sma20) / sma20) * 100

            return {
                "price": current_price,
                "atr_pct": float(atr_pct),
                "vwap_pct": float(vwap_pct)
            }
        except Exception as e:
            logger.debug(f"yfinance error for {ticker}: {e}")
            return None
