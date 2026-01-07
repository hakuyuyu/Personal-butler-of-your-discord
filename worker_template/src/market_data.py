"""
Market Data Service using yfinance.
Calculates technical metrics: Relative Strength (RS), VWAP, ATR.
"""

import logging
import asyncio
from typing import Dict, Optional, Tuple
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
import yfinance as yf

logger = logging.getLogger(__name__)

# Constants
BENCHMARK_SYMBOL = "SPY"
RS_PERIOD = 21  # 21 trading days (strict swing requirement)
ATR_PERIOD = 14
MIN_DATA_BARS = RS_PERIOD + ATR_PERIOD + 5  # Minimum bars needed for valid calculation


class MarketDataService:
    """Service to fetch market data and calculate technical metrics."""
    
    def __init__(self):
        self._cache: Dict[str, pd.DataFrame] = {}
        self._last_fetch: Dict[str, datetime] = {}
        self._cache_ttl = timedelta(minutes=15)  # Cache data for 15 mins
    
    async def get_enrichment_data(self, ticker: str) -> Dict[str, str]:
        """
        Fetch all technical metrics for a ticker.
        Returns a dictionary of formatted strings ready for the alert.
        """
        try:
            # Run yfinance fetch in a thread pool to avoid blocking async loop
            loop = asyncio.get_running_loop()
            
            # Fetch Ticker and Benchmark (SPY) data in parallel
            metrics, spy_metrics = await asyncio.gather(
                loop.run_in_executor(None, self._fetch_ticker_metrics, ticker),
                loop.run_in_executor(None, self._fetch_ticker_metrics, BENCHMARK_SYMBOL),
                return_exceptions=True
            )
            
            if isinstance(metrics, Exception) or metrics is None:
                logger.warning(f"Failed to fetch metrics for {ticker}: {metrics}")
                return {}
            
            if isinstance(spy_metrics, Exception) or spy_metrics is None:
                logger.warning(f"Failed to fetch SPY metrics: {spy_metrics}")
                # Can still return ticker metrics without RS comparison
                spy_metrics = None
            
            # RS CALCULATION SKIPPED - Not meaningful with daily data granularity
            # User uses 5-min real-time data on TradingView for RS
            # rs_score = "N/A"
            # if (spy_metrics ...):
            #     rs_val = (metrics["power_index"] - spy_metrics["power_index"]) * 100
            #     rs_score = f"{rs_val:+.0f}%"
            
            # Format output (without RS)
            
            # Format RSI
            rsi_str = "N/A"
            if metrics.get("rsi") is not None:
                rsi_str = f"{metrics['rsi']:.0f}"
            
            # Format output
            return {
                "vwap": metrics.get("vwap_status", "N/A"),
                "atr": f"{metrics['atr']:.2f} ({metrics['atr_pct']:.1f}%)",
                "rsi": rsi_str,  # RSI (14) from Yahoo Finance
                "trend": metrics.get("trend", "Neutral"),
                "news": metrics.get("news", ""),
                "raw_price": metrics['price'],
                "raw_atr": metrics['atr'],
            }
            
        except Exception as e:
            logger.error(f"Error in get_enrichment_data for {ticker}: {e}")
            return {}

    def _to_scalar(self, val) -> float:
        """Robustly convert pandas/numpy/scalar value to python float."""
        try:
            # Handle pandas/numpy types by converting to flat array
            arr = np.array(val)
            if arr.size > 0:
                return float(arr.flatten()[0])
            return 0.0
        except Exception:
            return 0.0

    def _fetch_ticker_metrics(self, ticker: str) -> Optional[Dict]:
        """
        Fetch DAILY OHLCV data and calculate: ATR, 21D Return, VWAP approximation.
        ZERO-HALLUCINATION: Returns data_valid=False if insufficient data.
        """
        try:
            # CRITICAL: Use DAILY data only for swing RS (21 trading days)
            df = yf.download(ticker, period="3mo", interval="1d", auto_adjust=True, progress=False)
            
            if df.empty:
                return None
            
            # Remove duplicate indices if any
            df = df[~df.index.duplicated(keep='first')]
            
            # Ensure columns are standard (yfinance sometimes uses MultiIndex)
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            
            # Remove duplicate columns if any (prevents DataFrame assignment errors)
            df = df.loc[:, ~df.columns.duplicated()]
            
            # ZERO-HALLUCINATION: Check if we have enough data
            data_valid = len(df) >= MIN_DATA_BARS
            
            # Get latest price
            current_price = self._to_scalar(df['Close'].iloc[-1])
            
            # 1. Calculate ATR (Average True Range)
            high = df['High']
            low = df['Low']
            close = df['Close']
            close_prev = close.shift(1)
            
            tr1 = high - low
            tr2 = (high - close_prev).abs()
            tr3 = (low - close_prev).abs()
            tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
            atr = tr.rolling(window=ATR_PERIOD).mean().iloc[-1]
            atr_pct = (atr / current_price) * 100
            
            # 2. Calculate 21-Day Return (for Swing Relative Strength)
            # Simple: (Close_today - Close_21d_ago) / Close_21d_ago
            power_index = None  # Default to None (will trigger N/A)
            if len(df) >= RS_PERIOD + 1:
                price_21d_ago = self._to_scalar(close.iloc[-(RS_PERIOD + 1)])
                if price_21d_ago > 0:
                    power_index = (current_price - price_21d_ago) / price_21d_ago
            
            # 3. Trend (EMA Crossover Cascade)
            # EMA 5 > EMA 10 > EMA 20 > EMA 50 -> Strong Bullish
            ema_5 = self._to_scalar(close.ewm(span=5, adjust=False).mean().iloc[-1])
            ema_10 = self._to_scalar(close.ewm(span=10, adjust=False).mean().iloc[-1])
            ema_20 = self._to_scalar(close.ewm(span=20, adjust=False).mean().iloc[-1])
            ema_50 = self._to_scalar(close.ewm(span=50, adjust=False).mean().iloc[-1])
            
            trend = "Neutral/Consolidating"
            if ema_5 > ema_10 > ema_20 > ema_50:
                trend = "Strong Bullish 📈"
            elif ema_5 < ema_10 < ema_20 < ema_50:
                trend = "Strong Bearish 📉"
            elif current_price > ema_50:
                trend = "Bias Long (Price > EMA50)"
            elif current_price < ema_50:
                trend = "Bias Short (Price < EMA50)"

            # 4. News Headlines (Catalysts)
            news_summary = "N/A"
            try:
                t = yf.Ticker(ticker)
                recent_news = t.news[:2]  # Top 2 headlines
                if recent_news:
                    news_items = [n.get('title', '') for n in recent_news]
                    news_summary = "; ".join(news_items)
            except Exception:
                pass
            
            # 4. VWAP Approximation (HLC3 * Vol / Vol sum) for the last session
            # Get data for the last day only
            last_date = df.index[-1].date()
            day_df = df[df.index.date == last_date].copy()
            
            vwap_status = "N/A"
            if not day_df.empty:
                day_df['TP'] = (day_df['High'] + day_df['Low'] + day_df['Close']) / 3
                day_df['TPV'] = day_df['TP'] * day_df['Volume']
                cumulative_tpv = day_df['TPV'].cumsum()
                cumulative_vol = day_df['Volume'].cumsum()
                vwap = (cumulative_tpv / cumulative_vol).iloc[-1]
                
                dist_pct = ((current_price - vwap) / vwap) * 100
                status = "Above" if current_price > vwap else "Below"
                vwap_status = f"{status} ({dist_pct:+.1f}%)"
            
            # 5. RSI (14) - Relative Strength Index
            # RSI = 100 - (100 / (1 + RS))
            # RS = Avg Gain / Avg Loss over 14 periods
            rsi_value = None
            rsi_period = 14
            if len(close) >= rsi_period + 1:
                delta = close.diff()
                gain = delta.where(delta > 0, 0.0)
                loss = (-delta).where(delta < 0, 0.0)
                
                avg_gain = gain.rolling(window=rsi_period).mean().iloc[-1]
                avg_loss = loss.rolling(window=rsi_period).mean().iloc[-1]
                
                if avg_loss != 0:
                    rs = avg_gain / avg_loss
                    rsi_value = 100 - (100 / (1 + rs))
                elif avg_gain > 0:
                    rsi_value = 100.0  # All gains, no losses
                else:
                    rsi_value = 50.0  # Neutral
            
            return {
                "price": current_price,
                "atr": atr,
                "atr_pct": atr_pct,
                "power_index": power_index,
                "vwap_status": vwap_status,
                "trend": trend,
                "rsi": rsi_value,  # RSI (14) from Yahoo Finance data
                "news": news_summary,  # Top 2 headlines
                "data_valid": data_valid
            }
            
        except Exception as e:
            logger.error(f"Error fetching metrics for {ticker}: {e}")
            return None
