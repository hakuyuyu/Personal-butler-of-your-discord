import logging
import asyncio
import time
import os
from typing import Optional
from openai import OpenAI
from .models import EnrichedFlow

logger = logging.getLogger(__name__)

# Constants
DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"
MODEL_NAME = "deepseek-chat"
SKILL_PATH = os.path.join(os.path.dirname(__file__), "../skills/flow_analysis.md")

class AIAnalyzer:
    def __init__(self, api_key: str):
        self.client = None
        if api_key:
            self.client = OpenAI(api_key=api_key, base_url=DEEPSEEK_BASE_URL)
        
        self.system_prompt = "You are a Senior Options Flow Analyst."
        try:
            if os.path.exists(SKILL_PATH):
                with open(SKILL_PATH, "r") as f:
                    self.system_prompt = f.read()
            else:
                logger.warning(f"Skill file not found at {SKILL_PATH}")
        except Exception as e:
            logger.error(f"Error loading skill: {e}")

    async def analyze(self, enriched: EnrichedFlow) -> str:
        if not self.client:
            return ""

        flow = enriched.normalized_flow
        mkt = enriched.market
        comp = enriched.computed
        
        user_prompt = f"""
Ticker: {flow.ticker}
Position: {flow.classified_position} ({flow.option_type.upper()} {flow.strike} Exp {flow.expiration})
Premium: ${flow.premium_usd:,.0f}
DTE: {comp.dte} ({comp.horizon})

Market Context:
Price: {mkt.price}
VWAP %: {mkt.vwap_pct:.2f}% if mkt.vwap_pct else "N/A"
ATR %: {mkt.atr_pct:.2f}% if mkt.atr_pct else "N/A"
"""
        try:
            loop = asyncio.get_running_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self.client.chat.completions.create(
                    model=MODEL_NAME,
                    messages=[
                        {"role": "system", "content": self.system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    temperature=0.3,
                    max_tokens=100
                )
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"AI Analysis Failed: {e}")
            return "⚠️ AI Unavailable\n💡 分析服务暂时不可用"
