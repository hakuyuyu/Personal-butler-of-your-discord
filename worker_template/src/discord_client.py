
import logging
import discord
from discord import Message
from datetime import datetime
import asyncio

from .config import Config
from .models import RawDiscordMessage, ComputedData, EnrichedFlow
from .feed_contract import FeedContractEngine
from .parser import ParserNormalizer
from .market_data import MarketDataService
from .ai_analyzer import AIAnalyzer
from .telegram_client import TelegramClient
from .idempotency import IdempotencyCache

logger = logging.getLogger(__name__)

class DiscordWorkerClient(discord.Client):
    def __init__(self, config: Config, telegram: TelegramClient, idempotency: IdempotencyCache):
        super().__init__()
        self.config = config
        self.telegram = telegram
        self.idempotency = idempotency
        
        # Modules
        self.contract_engine = FeedContractEngine()
        self.parser = ParserNormalizer(self.contract_engine)
        self.market_data = MarketDataService()
        self.ai = AIAnalyzer(config.deepseek_api_key)

    async def on_ready(self):
        logger.info(f"Worker connected as {self.user}")
        logger.info(f"Monitoring Channels: {self.config.channel_ids}")
        logger.info(f"Monitoring Users: {self.config.user_ids}")
        logger.info(f"Enrichment: {'Enabled' if self.config.enable_enrichment else 'Disabled'}")

    async def on_message(self, message: Message):
        if message.author == self.user:
            return

        # 1. Source Filtering
        is_monitored_channel = message.channel.id in self.config.channel_ids
        is_monitored_user = message.author.id in self.config.user_ids
        
        if not (is_monitored_channel or is_monitored_user):
            return

        # 2. Idempotency
        if not self.idempotency.check_and_add(message.id):
            return
            
        logger.info(f"Processing MSG {message.id} from {message.author.name}")

        # 3. Create Raw Object
        raw_msg = RawDiscordMessage(
            source="discord",
            source_id=str(message.channel.id),
            source_type="channel" if message.guild else "dm",
            message_id=str(message.id),
            author_id=str(message.author.id),
            timestamp=datetime.now().isoformat(),
            content=message.content,
            attachments=[a.url for a in message.attachments]
        )

        # 4. Pipeline Execution
        await self._run_pipeline(raw_msg)

    async def _run_pipeline(self, raw_msg: RawDiscordMessage):
        try:
            # A. Determine Contract
            # Look up by channel ID, else default
            contract = self.config.feed_contracts.get(raw_msg.source_id, 
                       self.config.feed_contracts.get("default", {}))
            
            # B. Parse & Normalize
            normalized = self.parser.parse(raw_msg, contract)
            if not normalized:
                logger.debug("Message not parsed as valid flow. Skipping.")
                return

            logger.info(f"Detected Flow: {normalized.ticker} {normalized.classified_position}")

            # C. Enrich (Market Data + Compute)
            market_data = await self.market_data.get_market_data(normalized.ticker)
            
            # Compute DTE
            dte = 0
            horizon = "Intraday"
            if normalized.expiration and normalized.expiration != "N/A":
                try:
                    exp_date = datetime.strptime(normalized.expiration, "%Y-%m-%d").date()
                    today = datetime.now().date()
                    dte = (exp_date - today).days
                    if dte < 7: horizon = "Short-Term/Gamma"
                    elif dte < 30: horizon = "Medium-Term"
                    else: horizon = "Long-Term/Positional"
                except:
                    pass
            
            computed = ComputedData(dte=dte, horizon=horizon)
            
            enriched = EnrichedFlow(
                normalized_flow=normalized,
                market=market_data,
                computed=computed
            )

            # D. AI Analysis
            verdict = ""
            reason = ""
            if self.config.enable_enrichment:
                logger.info(f"Running AI analysis for {normalized.ticker}...")
                analysis_text = await self.ai.analyze(enriched)
                # Parse the AI 2-line output if possible, or just attach
                verdict = analysis_text
            
            # E. Format & Publish
            formatted_msg = self._format_alert(enriched, verdict)
            await self.telegram.send_message(formatted_msg)
            logger.info("Alert sent to Telegram.")

        except Exception as e:
            logger.exception(f"Pipeline failed: {e}")

    def _format_alert(self, enriched: EnrichedFlow, ai_verdict: str) -> str:
        f = enriched.normalized_flow
        m = enriched.market
        c = enriched.computed
        
        # Emojis based on position
        pos_emoji = "🤔"
        if "long_call" in f.classified_position: pos_emoji = "🐂 Long Call"
        elif "long_put" in f.classified_position: pos_emoji = "🐻 Long Put"
        elif "short_put" in f.classified_position: pos_emoji = "🐂 Short Put (Bullish)"
        elif "short_call" in f.classified_position: pos_emoji = "🐻 Short Call (Bearish)"
        
        # Spec format
        # $TICKER | Call/Put | Expiry (XX DTE) | $Premium
        row1 = f"${f.ticker} | {f.option_type.upper()} | {f.expiration} ({c.dte}d) | ${f.premium_usd:,.0f}"
        row2 = f"📌 Position: {pos_emoji}"
        row3 = f"📊 Price: {m.price} | VWAP: {m.vwap_pct:.1f}% | ATR: {m.atr_pct:.1f}%" if m.atr_pct else f"📊 Price: {m.price}"
        row4 = f"🎯 Horizon: {c.horizon}"
        
        msg = f"{row1}\n{row2}\n{row3}\n{row4}"
        if ai_verdict:
            msg += f"\n\n{ai_verdict}"
            
        return msg

def create_discord_client(config: Config, telegram: TelegramClient, idempotency: IdempotencyCache = None):
    if not idempotency:
        idempotency = IdempotencyCache()
    return DiscordWorkerClient(config, telegram, idempotency)
