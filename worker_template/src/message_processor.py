"""
Message processor for Discord trading alerts.
Extracts tickers, cleans Discord artifacts, and formats for Telegram.
"""

import re


# Regex patterns for ticker extraction
# Matches: $NVDA, NASDAQ:NVDA, NYSE:AAPL, or standalone NVDA (with word boundaries)
TICKER_PATTERNS = [
    r'\$([A-Z]{1,5})\b',           # $NVDA
    r'\b([A-Z]{2,6}):([A-Z]{1,5})\b',  # NASDAQ:NVDA
]

# Compiled pattern to match $SYMBOL or EXCHANGE:SYMBOL
TICKER_REGEX = re.compile(
    r'\$([A-Z]{1,5})\b|'           # $NVDA -> captures in group 1
    r'\b[A-Z]{2,6}:([A-Z]{1,5})\b',  # NASDAQ:NVDA -> captures in group 2
    re.IGNORECASE
)

# Discord mention patterns to remove
DISCORD_MENTION_PATTERNS = [
    r'@everyone\s*',               # @everyone
    r'@here\s*',                   # @here
    r'<@!?\d+>\s*',               # User mentions <@123456789> or <@!123456789>
    r'<@&\d+>\s*',                # Role mentions <@&123456789>
    r'<#\d+>\s*',                 # Channel mentions <#123456789>
]

# Compiled pattern for Discord artifacts
DISCORD_ARTIFACTS_REGEX = re.compile(
    '|'.join(DISCORD_MENTION_PATTERNS),
    re.IGNORECASE
)


def extract_tickers(text: str) -> set[str]:
    """
    Extract ticker symbols from message text.
    
    Recognizes formats:
        - $NVDA
        - NASDAQ:NVDA
        - NYSE:AAPL
        
    Args:
        text: Message text to parse.
        
    Returns:
        Set of uppercase ticker symbols.
        
    Examples:
        >>> extract_tickers("$NVDA 850 C adding on dips")
        {'NVDA'}
        >>> extract_tickers("NASDAQ:AAPL calls looking good")
        {'AAPL'}
        >>> extract_tickers("$PLTR and $AMD both moving")
        {'PLTR', 'AMD'}
    """
    tickers = set()
    
    for match in TICKER_REGEX.finditer(text):
        # Group 1 is from $SYMBOL pattern, Group 2 is from EXCHANGE:SYMBOL
        symbol = match.group(1) or match.group(2)
        if symbol:
            tickers.add(symbol.upper())
    
    return tickers


def clean_message(text: str) -> str:
    """
    Remove Discord-specific artifacts from message text.
    
    Removes:
        - @everyone
        - @here
        - User mentions (<@123456789>)
        - Role mentions (<@&123456789>)
        - Channel mentions (<#123456789>)
        
    Preserves:
        - All other text including commentary
        - Ticker mentions ($NVDA, NASDAQ:AAPL)
        - Trading information
        
    Args:
        text: Raw Discord message text.
        
    Returns:
        Cleaned text with Discord artifacts removed.
        
    Examples:
        >>> clean_message("@everyone $NVDA calls!")
        '$NVDA calls!'
        >>> clean_message("$AAPL 180C dont chase")
        '$AAPL 180C dont chase'
    """
    # Remove Discord mentions
    cleaned = DISCORD_ARTIFACTS_REGEX.sub('', text)
    
    # Clean up any double spaces and trim
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    
    return cleaned


def is_premium(tickers: set[str], premium_set: set[str]) -> bool:
    """
    Check if any ticker in the message is in the premium list.
    
    Args:
        tickers: Set of ticker symbols extracted from message.
        premium_set: Set of premium ticker symbols.
        
    Returns:
        True if at least one ticker is premium, False otherwise.
    """
    return bool(tickers & premium_set)


def format_telegram_message(text: str, is_premium_msg: bool) -> str:
    """
    Format message for Telegram output.
    
    Args:
        text: Cleaned message text.
        is_premium_msg: Whether the message contains a premium ticker.
        
    Returns:
        Formatted message with ⭐ prefix if premium.
        
    Examples:
        >>> format_telegram_message("$NVDA 850 C adding", True)
        '⭐ $NVDA 850 C adding'
        >>> format_telegram_message("$OPEN 8 C dont chase", False)
        '$OPEN 8 C dont chase'
    """
    if is_premium_msg:
        return f"⭐ {text}"
    return text


def process_message(text: str, premium_tickers: set[str]) -> str:
    """
    Process a Discord message for Telegram forwarding.
    
    Full pipeline:
        1. Extract ticker symbols
        2. Check premium status
        3. Clean Discord artifacts
        4. Format for Telegram
        
    Args:
        text: Raw Discord message text.
        premium_tickers: Set of premium ticker symbols.
        
    Returns:
        Formatted message ready for Telegram.
    """
    tickers = extract_tickers(text)
    is_premium_msg = is_premium(tickers, premium_tickers)
    cleaned = clean_message(text)
    return format_telegram_message(cleaned, is_premium_msg)
