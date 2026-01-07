"""
In-memory idempotency cache to prevent duplicate Telegram messages.
Uses an LRU approach to limit memory usage.
"""

from collections import OrderedDict
from threading import Lock


class IdempotencyCache:
    """
    LRU cache for tracking processed Discord message IDs.
    Thread-safe for concurrent access.
    """
    
    def __init__(self, max_size: int = 10000):
        """
        Initialize the cache.
        
        Args:
            max_size: Maximum number of message IDs to store.
        """
        self._cache: OrderedDict[int, bool] = OrderedDict()
        self._max_size = max_size
        self._lock = Lock()
    
    def check_and_add(self, message_id: int) -> bool:
        """
        Check if a message ID has been processed, and add it if not.
        
        Args:
            message_id: Discord message ID to check.
            
        Returns:
            True if the message is new (should be processed).
            False if the message was already processed (duplicate).
        """
        with self._lock:
            if message_id in self._cache:
                # Move to end (most recently used)
                self._cache.move_to_end(message_id)
                return False
            
            # Add new entry
            self._cache[message_id] = True
            
            # Evict oldest if over capacity
            while len(self._cache) > self._max_size:
                self._cache.popitem(last=False)
            
            return True
    
    def contains(self, message_id: int) -> bool:
        """
        Check if a message ID is in the cache (without modifying).
        
        Args:
            message_id: Discord message ID to check.
            
        Returns:
            True if the message ID is cached.
        """
        with self._lock:
            return message_id in self._cache
    
    def size(self) -> int:
        """Return the current size of the cache."""
        with self._lock:
            return len(self._cache)
    
    def clear(self) -> None:
        """Clear all entries from the cache."""
        with self._lock:
            self._cache.clear()
