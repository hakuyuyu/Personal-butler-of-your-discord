"""
Premium ticker list parser.
Loads tickers from file and provides O(1) lookup for premium status.
"""

from pathlib import Path
from typing import Union


def load_premium_tickers(filepath: Union[str, Path] = "premium_tickers.txt") -> set:
    """
    Load premium tickers from a file.
    
    File format:
        - One ticker per line in format EXCHANGE:SYMBOL (e.g., NASDAQ:NVDA)
        - Lines starting with # are treated as comments and ignored
        - Empty lines are ignored
        
    Args:
        filepath: Path to the premium tickers file.
        
    Returns:
        Set of uppercase ticker symbols (without exchange prefix).
        
    Example:
        File content:
            NASDAQ:NVDA
            ###Comment line
            NYSE:UNH
            
        Returns: {'NVDA', 'UNH'}
    """
    tickers = set()
    filepath = Path(filepath)
    
    if not filepath.exists():
        print(f"Warning: Premium tickers file not found: {filepath}")
        return tickers
    
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            
            # Skip empty lines and comments
            if not line or line.startswith("#"):
                continue
            
            # Extract symbol from EXCHANGE:SYMBOL format
            if ":" in line:
                _, symbol = line.split(":", 1)
                tickers.add(symbol.upper().strip())
            else:
                # Handle bare symbols just in case
                tickers.add(line.upper())
    
    return tickers
