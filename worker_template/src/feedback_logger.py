"""
Feedback Logger (Data Flywheel).
Captures implicit feedback (Discord reactions) to improve the AI Skill.
"""
import json
import logging
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)

FEEDBACK_FILE = Path("evals/feedback.jsonl")

class FeedbackLogger:
    """Logs user feedback on AI judgments."""
    
    @staticmethod
    def log_reaction(message_content: str, reaction: str, user: str, channel: str):
        """
        Log a reaction event.
        
        Args:
            message_content: The full text of the bot message (including AI analysis).
            reaction: The emoji used (e.g. ✅, ❌).
            user: Username of the reactor.
            channel: Channel name.
        """
        try:
            # Ensure directory exists
            FEEDBACK_FILE.parent.mkdir(parents=True, exist_ok=True)
            
            entry = {
                "timestamp": datetime.utcnow().isoformat(),
                "user": user,
                "channel": channel,
                "reaction": reaction,
                "message_content": message_content
            }
            
            with open(FEEDBACK_FILE, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry) + "\n")
                
            logger.info(f"Logged feedback from {user}: {reaction}")
            
        except Exception as e:
            logger.error(f"Failed to log feedback: {e}")
