import re
from datetime import datetime, date
from typing import Optional, Dict, List, Any
from dateutil import parser as date_parser

from .models import NormalizedFlow, RawDiscordMessage
from .feed_contract import FeedContractEngine

class ParserNormalizer:
    def __init__(self, contract_engine: FeedContractEngine):
        self.contract_engine = contract_engine
        
        # Regex patterns
        # 1. $TICKER
        # 2. TICKER C/P/Call/Put (e.g. NVDA Call)
        # 3. TICKER STRIKE (e.g. SPY 450P)
        self.ticker_pattern = re.compile(
            r'\$([A-Z]{1,5})\b|'
            r'\b([A-Z]{1,5})\s+(?:C|P|Call|Put|Calls|Puts)\b|' 
            r'\b([A-Z]{1,5})\s+\d+(?:[\.\d]+)?(?:C|P|Call|Put)?\b',
            re.IGNORECASE
        )
        self.strike_pattern = re.compile(r'\b(\d+(?:\.\d+)?)\s*(?:C|P|Call|Put)\b', re.IGNORECASE)
        self.expiry_pattern = re.compile(r'\b(\d{1,2}/\d{1,2}(?:/\d{2,4})?|\d{4}-\d{2}-\d{2})\b')
        self.premium_pattern = re.compile(r'(?:@|Price|Prem|Premium)[:\s]*\$?([\d,]+(?:\.\d+)?)(?:\s*(k|m|b))?', re.IGNORECASE)
        self.type_pattern = re.compile(r'\b(Call|Piut|C|P)\b', re.IGNORECASE)
        
        # Sentiment/Flag keywords
        self.bullish_keywords = {'bull', 'bullish', 'long', 'call flow', 'ask side'}
        self.bearish_keywords = {'bear', 'bearish', 'short', 'put flow', 'bid side'}
        self.flags_map = {
            'STO': 'STO', 'SELL TO OPEN': 'STO',
            'BTO': 'BTO', 'BUY TO OPEN': 'BTO',
            'STC': 'STC', 'SELL TO CLOSE': 'STC',
            'BTC': 'BTC', 'BUY TO CLOSE': 'BTC',
            'OPENING': 'BTO',
            'CLOSING': 'STC'
        }

    def parse(self, raw_msg: RawDiscordMessage, contract_config: Dict) -> Optional[NormalizedFlow]:
        content = raw_msg.content
        
        # 1. Extract Ticker
        ticker_match = self.ticker_pattern.search(content)
        if not ticker_match:
            return None # Essential field
        # Groups: 1=$TICK, 2=TICK TYPE, 3=TICK STRIKE
        ticker = (ticker_match.group(1) or ticker_match.group(2) or ticker_match.group(3)).upper()
        
        # 2. Extract Option Type & Strike
        # Look for "615P" or "615 P" or "615 Call"
        strike_match = self.strike_pattern.search(content)
        option_type = None
        strike = 0.0
        
        if strike_match:
            strike = float(strike_match.group(1))
            full_strike_str = strike_match.group(0).upper()
            if 'C' in full_strike_str and 'P' not in full_strike_str: 
                option_type = 'call'
            elif 'P' in full_strike_str and 'C' not in full_strike_str:
                option_type = 'put'
            elif 'CALL' in full_strike_str:
                option_type = 'call'
            elif 'PUT' in full_strike_str:
                option_type = 'put'
        
        if not option_type:
            # Fallback check
            if re.search(r'\b(Call|C)\b', content, re.IGNORECASE):
                option_type = 'call'
            elif re.search(r'\b(Put|P)\b', content, re.IGNORECASE):
                option_type = 'put'
        
        if not option_type or not strike:
            return None # Minimum viable flow data
            
        # 3. Extract Expiry
        expiry_match = self.expiry_pattern.search(content)
        expiration = None
        if expiry_match:
            try:
                dt = date_parser.parse(expiry_match.group(1))
                expiration = dt.strftime("%Y-%m-%d")
            except:
                pass
        
        # 4. Extract Premium
        premium = 0.0
        prem_match = self.premium_pattern.search(content)
        if prem_match:
            val_str = prem_match.group(1).replace(',', '')
            multiplier = prem_match.group(2)
            try:
                val = float(val_str)
                if multiplier:
                    mult = multiplier.lower()
                    if mult == 'k': val *= 1000
                    elif mult == 'm': val *= 1000000
                    elif mult == 'b': val *= 1000000000
                premium = val
            except:
                pass
                
        # 5. Determine Sentiment & Flags
        lower_content = content.lower()
        sentiment = 'neutral'
        if any(w in lower_content for w in self.bullish_keywords):
            sentiment = 'bullish'
        elif any(w in lower_content for w in self.bearish_keywords):
            sentiment = 'bearish'
            
        # Refine sentiment based on type if not explicit
        if sentiment == 'neutral':
             sentiment = 'bullish' if option_type == 'call' else 'bearish'

        found_flags = []
        upper_content = content.upper()
        for k, v in self.flags_map.items():
            if k in upper_content:
                found_flags.append(v)
        
        # 6. Apply Feed Contract
        classified = self.contract_engine.apply(
            sentiment=sentiment,
            option_type=option_type,
            flags=found_flags,
            contract=contract_config
        )
        
        return NormalizedFlow(
            ticker=ticker,
            underlying=ticker,
            option_type=option_type,
            strike=strike,
            expiration=expiration or "N/A",
            premium_usd=premium,
            labels={"sentiment": sentiment, "flags": found_flags},
            classified_position=classified,
            contract_applied=f"{contract_config.get('name', 'default')}:{contract_config.get('version', '0')}"
        )
