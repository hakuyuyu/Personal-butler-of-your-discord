import unittest
import sys
import os

# Ensure project root is in path
project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
sys.path.append(project_root)

from worker_template.src.models import RawDiscordMessage
from worker_template.src.feed_contract import FeedContractEngine
from worker_template.src.parser import ParserNormalizer

class TestPipeline(unittest.TestCase):
    def setUp(self):
        self.engine = FeedContractEngine()
        self.parser = ParserNormalizer(self.engine)
        self.contract = {
            "encoding_rules": {
                "bullish_put": "short_put",
                "bearish_call": "short_call"
            },
            "action_flag_priority": ["STO", "BTO"],
            "defaults": {"no_flag_action": "buy_side"}
        }

    def test_parsing_standard_call(self):
        msg = RawDiscordMessage(
            source="discord", source_id="1", source_type="channel", 
            message_id="100", author_id="u1", timestamp="2024-01-01",
            content="$NVDA 615C 02/06 @ 1.9"
        )
        flow = self.parser.parse(msg, self.contract)
        self.assertIsNotNone(flow)
        self.assertEqual(flow.ticker, "NVDA")
        self.assertEqual(flow.strike, 615.0)
        self.assertEqual(flow.option_type, "call")
        self.assertEqual(flow.classified_position, "long_call")

    def test_parsing_bullish_put_rule(self):
        msg = RawDiscordMessage(
            source="discord", source_id="1", source_type="channel", 
            message_id="101", author_id="u1", timestamp="2024-01-01",
            content="Bullish flow detected: SPY 450P expiring 2024-02-16"
        )
        flow = self.parser.parse(msg, self.contract)
        self.assertIsNotNone(flow)
        self.assertEqual(flow.ticker, "SPY")
        self.assertEqual(flow.option_type, "put")
        self.assertEqual(flow.classified_position, "short_put")

    def test_parsing_sto_flag(self):
        msg = RawDiscordMessage(
            source="discord", source_id="1", source_type="channel", 
            message_id="102", author_id="u1", timestamp="2024-01-01",
            content="STO $TSLA 200C 1.5m premium"
        )
        flow = self.parser.parse(msg, self.contract)
        self.assertIsNotNone(flow)
        self.assertEqual(flow.classified_position, "short_call")
        self.assertTrue("STO" in flow.labels["flags"])

if __name__ == '__main__':
    unittest.main()
