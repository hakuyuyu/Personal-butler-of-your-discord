"""
Contextual Denoiser for Discord Messages.
Strips noise to maximize token efficiency for AI analysis.
"""
import re

class MessageDenoiser:
    """Removes non-essential text from trading alerts."""
    
    # Pre-compiled patterns
    PATTERNS = [
        (r"<@&?\d+>", ""),              # Role/User mentions (e.g. <@&123456>)
        (r"@\w+", ""),                  # Simple @mentions
        (r"https?://\S+", ""),          # URLs
        (r"Sent by Bot.*", ""),         # Bot signatures
        (r"\[.*?\]", ""),               # Markdown links like [Link Text]...
        (r"\b(join|subscribe|discord\.gg)\b.*", ""), # Promo text
        (r"\s+", " "),                  # Collapse multiple spaces
    ]
    
    @classmethod
    def clean(cls, text: str) -> str:
        """
        Clean the message text.
        
        Args:
            text: Raw Discord message.
            
        Returns:
            Cleaned high-signal text.
        """
        if not text:
            return ""
            
        cleaned = text
        for pattern, replacement in cls.PATTERNS:
            cleaned = re.sub(pattern, replacement, cleaned, flags=re.IGNORECASE)
            
        return cleaned.strip()
