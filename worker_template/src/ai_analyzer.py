import logging
import asyncio
import os
from openai import OpenAI
from .models import EnrichedFlow

logger = logging.getLogger(__name__)

# Groq API (Free, 30 req/min, Llama 3.1 70B)
GROQ_BASE_URL = "https://api.groq.com/openai/v1"
GROQ_MODEL = "llama-3.3-70b-versatile"
SKILL_PATH = os.path.join(os.path.dirname(__file__), "../skills/flow_analysis.md")


class AIAnalyzer:
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.getenv("GROQ_API_KEY", "")
        self.client = None
        
        if self.api_key:
            self.client = OpenAI(api_key=self.api_key, base_url=GROQ_BASE_URL)
        
        # Load prompt
        self.system_prompt = "You are a Senior Options Flow Analyst."
        try:
            if os.path.exists(SKILL_PATH):
                with open(SKILL_PATH, "r") as f:
                    self.system_prompt = f.read()
        except Exception as e:
            logger.warning(f"Could not load skill prompt: {e}")

    async def analyze(self, enriched: EnrichedFlow) -> str:
        if not self.client:
            return ""

        flow = enriched.normalized_flow
        mkt = enriched.market
        comp = enriched.computed
        
        user_prompt = f"""Analyze this options flow:

Ticker: {flow.ticker}
Position: {flow.classified_position} ({flow.option_type.upper()} ${flow.strike} Exp {flow.expiration})
Premium: ${flow.premium_usd:,.0f}
DTE: {comp.dte} days ({comp.horizon})

Market Context:
- Price: ${mkt.price:.2f}
- VWAP Distance: {mkt.vwap_pct:.1f}%
- ATR (Volatility): {mkt.atr_pct:.1f}%

Provide your verdict in the required format."""

        try:
            loop = asyncio.get_running_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self.client.chat.completions.create(
                    model=GROQ_MODEL,
                    messages=[
                        {"role": "system", "content": self.system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    temperature=0.3,
                    max_tokens=150
                )
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"Groq AI error: {e}")
            return "⚠️ AI Unavailable"
