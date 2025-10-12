"""
Query Detector - Efficiently detects if a message is a natural language query
Uses compiled regex patterns for performance
"""
import re
from typing import Pattern, List
from functools import lru_cache


class QueryDetector:
    """
    Detects if a user message is a natural language query for API operations
    Uses pre-compiled regex patterns for optimal performance
    """

    def __init__(self):
        """Initialize with compiled patterns"""
        self._patterns: List[Pattern] = self._compile_patterns()

    @staticmethod
    def _compile_patterns() -> List[Pattern]:
        """
        Compile regex patterns for query detection

        Returns:
            List of compiled regex patterns
        """
        pattern_strings = [
            # Retrieval verbs
            r'\b(get|show|list|find|fetch|retrieve|display|search|view)\b',
            # Creation verbs
            r'\b(create|add|new|make|generate|insert)\b',
            # Update verbs
            r'\b(update|change|modify|edit|mark|set|alter)\b',
            # Deletion verbs
            r'\b(delete|remove|cancel|drop|clear)\b',
            # Domain entities (customize based on your domain)
            r'\b(invoice|invoices|client|clients|customer|payment|order|transaction)\b',
            # Question words at start
            r'^\s*(what|how|when|where|which|who|why)\b',
            # Query-like structures
            r'\b(how many|how much|total|count|sum)\b',
        ]

        return [re.compile(pattern, re.IGNORECASE) for pattern in pattern_strings]

    def is_query(self, content: str) -> bool:
        """
        Check if the message content is a query

        Args:
            content: Message content to analyze

        Returns:
            True if the content appears to be a query, False otherwise
        """
        if not content or not isinstance(content, str):
            return False

        content = content.strip()

        # Quick length check - very short messages unlikely to be queries
        if len(content) < 3:
            return False

        # Check against all patterns
        for pattern in self._patterns:
            if pattern.search(content):
                return True

        return False

    @lru_cache(maxsize=1000)
    def is_query_cached(self, content: str) -> bool:
        """
        Cached version of is_query for repeated queries

        Args:
            content: Message content to analyze

        Returns:
            True if the content appears to be a query, False otherwise
        """
        return self.is_query(content)

    def get_query_confidence(self, content: str) -> float:
        """
        Get a confidence score for how likely this is a query

        Args:
            content: Message content to analyze

        Returns:
            Confidence score between 0.0 and 1.0
        """
        if not content:
            return 0.0

        matches = 0
        for pattern in self._patterns:
            if pattern.search(content):
                matches += 1

        # Normalize to 0-1 range
        max_score = min(len(self._patterns), 3)  # Cap at 3 matches for full confidence
        return min(matches / max_score, 1.0)


# Global query detector instance
query_detector = QueryDetector()
