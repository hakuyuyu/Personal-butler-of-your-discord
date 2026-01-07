"""
AI Analysis Service using DeepSeek.
Analyzes trading flow with technical context to provide quality judgment.
Uses OpenAI-compatible API.
"""

import logging
import asyncio
import time
from typing import Dict
from openai import OpenAI

logger = logging.getLogger(__name__)

from .denoiser import MessageDenoiser

# Constants
DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"
MODEL_NAME = "deepseek-chat"  # V3, not thinking mode
RATE_LIMIT_DELAY = 1.0  # 1 second between calls (60 RPM limit)
SKILL_PATH = "skills/flow_analysis.md"


class RateLimiter:
    """Simple rate limiter to respect API constraints."""
    
    def __init__(self, delay_seconds: float):
        self.delay = delay_seconds
        self.last_call_time = 0.0
        self._lock = asyncio.Lock()
    
    async def wait(self):
        """Wait if necessary to respect rate limit."""
        async with self._lock:
            now = time.time()
            elapsed = now - self.last_call_time
            if elapsed < self.delay:
                wait_time = self.delay - elapsed
                logger.debug(f"Rate limiter: waiting {wait_time:.2f}s")
                await asyncio.sleep(wait_time)
            self.last_call_time = time.time()


class AIAnalyzer:
    """Service to analyze trading flow using DeepSeek LLM."""
    
    def __init__(self, api_key: str):
        if not api_key:
            logger.warning("No DeepSeek API key provided. AI analysis disabled.")
            self._client = None
            return
            
        # Load Skill Recipe (system prompt)
        try:
            with open(SKILL_PATH, "r") as f:
                self._system_prompt = f.read()
            logger.info(f"Loaded Skill Recipe from {SKILL_PATH}")
        except Exception as e:
            logger.error(f"Failed to load Skill Recipe: {e}. Using fallback.")
            self._system_prompt = "You are a Senior Options Flow Analyst."

        # Initialize DeepSeek client (OpenAI-compatible)
        self._client = OpenAI(
            api_key=api_key,
            base_url=DEEPSEEK_BASE_URL
        )
        self._rate_limiter = RateLimiter(RATE_LIMIT_DELAY)

    async def analyze_flow(self, ticker: str, flow_text: str, metrics: Dict[str, str]) -> str:
        """
        Analyze flow alert with technical metrics.
        Returns a formatted judgment string.
        """
        if not self._client:
            return ""
        
        # Skip analysis if metrics are empty (no data)
        if not metrics:
            return "⚠️ Skipped (No Market Data)"

        try:
            # Respect rate limit
            await self._rate_limiter.wait()
            
            # Denoise input
            clean_flow = MessageDenoiser.clean(flow_text)
            
            # Construct user prompt with market context
            user_prompt = f"""Analyze this Options Flow Event:

Ticker: {ticker}
Flow Details: {clean_flow}

Real-Time Market Data:
- Current Price: {metrics.get('raw_price', 'N/A')}
- VWAP Position: {metrics.get('vwap', 'N/A')}
- ATR (Volatility): {metrics.get('atr', 'N/A')}
- RSI (14): {metrics.get('rsi', 'N/A')}
- Trend (SMA50): {metrics.get('trend', 'N/A')}
- Recent News: {metrics.get('news', 'N/A')}

Provide your analysis in the required output format."""
            
            # Run API call in thread pool (sync client)
            loop = asyncio.get_running_loop()
            response = await loop.run_in_executor(
                None, 
                lambda: self._client.chat.completions.create(
                    model=MODEL_NAME,
                    messages=[
                        {"role": "system", "content": self._system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    temperature=0.3,  # Lower for consistent analysis
                    max_tokens=500
                )
            )
            
            if response.choices and response.choices[0].message.content:
                return response.choices[0].message.content.strip()
            return "⚠️ Analysis Failed"
            
        except Exception as e:
            logger.error(f"DeepSeek AI error for {ticker}: {e}")
            return "⚠️ AI Unavailable"
