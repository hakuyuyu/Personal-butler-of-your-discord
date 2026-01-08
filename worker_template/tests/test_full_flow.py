import unittest
import sys
import os
from unittest.mock import MagicMock, AsyncMock

# Ensure project root is in path
project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
sys.path.append(project_root)

from worker_template.src.models import RawDiscordMessage, MarketData, ComputedData, EnrichedFlow
from worker_template.src.feed_contract import FeedContractEngine
from worker_template.src.parser import ParserNormalizer
from worker_template.src.discord_client import DiscordWorkerClient
from worker_template.src.config import Config

class TestFullFlow(unittest.TestCase):
    def setUp(self):
        self.config = MagicMock(spec=Config)
        self.config.feed_contracts = {}
        self.config.channel_ids = {123}
        self.config.user_ids = set()
        self.config.enable_enrichment = True
        self.config.deepseek_api_key = "fake"
        
        self.telegram = AsyncMock()
        self.idempotency = MagicMock()
        self.idempotency.check_and_add.return_value = True
        
        self.client = DiscordWorkerClient(self.config, self.telegram, self.idempotency)
        # Mock external services
        self.client.market_data.get_market_data = AsyncMock(return_value=MarketData(price=100.0, vwap_pct=1.0, atr_pct=2.0))
        self.client.ai.analyze = AsyncMock(return_value="✅ Bullish\n💡 Low risk entry")

    def test_pipeline_execution(self):
        import asyncio
        msg = MagicMock()
        msg.id = 999
        msg.channel.id = 123
        msg.author.id = 456
        msg.author.name = "TestUser"
        msg.guild = True
        msg.content = "$NVDA 150C 01/20 @ 2.5"
        msg.attachments = []

        # Run the pipeline
        asyncio.run(self.client.on_message(msg))

        # Check Telegram sent
        self.telegram.send_message.assert_called_once()
        args = self.telegram.send_message.call_args[0][0]
        
        self.assertIn("$NVDA", args)
        self.assertIn("150.0", args) # Strike
        self.assertIn("100.0", args) # Price
        self.assertIn("Bullish", args) # AI Verdict

if __name__ == '__main__':
    unittest.main()
