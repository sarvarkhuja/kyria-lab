"""
Unit tests for refactored services
Run with: pytest tests/test_services.py -v
"""
import pytest
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime

from app.services.query_detector import QueryDetector, query_detector
from app.services.cache_service import TTLCache, CacheService
from app.core.exceptions import ValidationError, AppException


class TestQueryDetector:
    """Tests for QueryDetector"""

    def test_is_query_with_retrieval_verbs(self):
        """Test detection of retrieval verbs"""
        detector = QueryDetector()

        assert detector.is_query("Get the latest invoices") == True
        assert detector.is_query("Show me all clients") == True
        assert detector.is_query("List paid invoices") == True
        assert detector.is_query("Find invoice 123") == True

    def test_is_query_with_action_verbs(self):
        """Test detection of action verbs"""
        detector = QueryDetector()

        assert detector.is_query("Create a new invoice") == True
        assert detector.is_query("Update invoice status") == True
        assert detector.is_query("Delete old records") == True

    def test_is_query_with_question_words(self):
        """Test detection of question words"""
        detector = QueryDetector()

        assert detector.is_query("What are the latest invoices?") == True
        assert detector.is_query("How many invoices do we have?") == True
        assert detector.is_query("When was invoice 123 created?") == True

    def test_is_not_query_with_casual_conversation(self):
        """Test that casual conversation is not detected as query"""
        detector = QueryDetector()

        assert detector.is_query("Hello there") == False
        assert detector.is_query("Thank you") == False
        assert detector.is_query("That's great!") == False
        assert detector.is_query("I see") == False

    def test_is_query_with_empty_string(self):
        """Test handling of empty string"""
        detector = QueryDetector()

        assert detector.is_query("") == False
        assert detector.is_query(None) == False

    def test_get_query_confidence(self):
        """Test confidence scoring"""
        detector = QueryDetector()

        # High confidence (multiple matches)
        confidence = detector.get_query_confidence("Get all invoices for client X")
        assert confidence > 0.5

        # Low confidence (no matches)
        confidence = detector.get_query_confidence("Hello")
        assert confidence == 0.0

    def test_query_detector_caching(self):
        """Test that caching works"""
        detector = QueryDetector()

        # First call
        result1 = detector.is_query_cached("Get latest invoices")

        # Second call (should be cached)
        result2 = detector.is_query_cached("Get latest invoices")

        assert result1 == result2 == True


class TestTTLCache:
    """Tests for TTLCache"""

    def test_cache_set_and_get(self):
        """Test basic set and get operations"""
        cache = TTLCache(maxsize=100, ttl_seconds=3600)

        cache.set("key1", "value1")
        assert cache.get("key1") == "value1"

    def test_cache_miss(self):
        """Test cache miss returns None"""
        cache = TTLCache(maxsize=100, ttl_seconds=3600)

        assert cache.get("nonexistent") is None

    def test_cache_eviction(self):
        """Test LRU eviction when maxsize is reached"""
        cache = TTLCache(maxsize=3, ttl_seconds=3600)

        cache.set("key1", "value1")
        cache.set("key2", "value2")
        cache.set("key3", "value3")

        # This should evict key1 (oldest)
        cache.set("key4", "value4")

        assert cache.get("key1") is None
        assert cache.get("key4") == "value4"

    def test_cache_clear(self):
        """Test cache clearing"""
        cache = TTLCache(maxsize=100, ttl_seconds=3600)

        cache.set("key1", "value1")
        cache.set("key2", "value2")

        cache.clear()

        assert cache.size() == 0
        assert cache.get("key1") is None

    def test_cache_size(self):
        """Test cache size tracking"""
        cache = TTLCache(maxsize=100, ttl_seconds=3600)

        assert cache.size() == 0

        cache.set("key1", "value1")
        assert cache.size() == 1

        cache.set("key2", "value2")
        assert cache.size() == 2


class TestCacheService:
    """Tests for CacheService"""

    def test_generate_key_consistency(self):
        """Test that same inputs generate same key"""
        service = CacheService()

        key1 = service.generate_key("query1", context={"user": "123"})
        key2 = service.generate_key("query1", context={"user": "123"})

        assert key1 == key2

    def test_generate_key_different_for_different_inputs(self):
        """Test that different inputs generate different keys"""
        service = CacheService()

        key1 = service.generate_key("query1", context={"user": "123"})
        key2 = service.generate_key("query2", context={"user": "123"})

        assert key1 != key2

    def test_cache_stats(self):
        """Test cache statistics"""
        service = CacheService()

        stats = service.get_cache_stats()

        assert "classification_cache" in stats
        assert "response_cache" in stats
        assert "api_cache" in stats

        assert stats["classification_cache"]["maxsize"] == 500

    def test_clear_all(self):
        """Test clearing all caches"""
        service = CacheService()

        # Add some items
        service.classification_cache.set("key1", "value1")
        service.response_cache.set("key2", "value2")

        # Clear all
        service.clear_all()

        # Verify all are empty
        assert service.classification_cache.size() == 0
        assert service.response_cache.size() == 0


# Fixtures for async tests
@pytest.fixture
def mock_db():
    """Mock database session"""
    return AsyncMock()


@pytest.fixture
def mock_user():
    """Mock user object"""
    user = Mock()
    user.id = "user123"
    user.username = "testuser"
    user.is_active = True
    return user


# Example async test
@pytest.mark.asyncio
async def test_conversation_service_example(mock_db, mock_user):
    """Example test for conversation service (requires actual implementation)"""
    # This is a template - actual tests would go here
    from app.services.conversation_service import conversation_service

    # Mock the database response
    mock_db.execute.return_value.scalar_one_or_none.return_value = None

    # Test get_or_create_conversation
    # result = await conversation_service.get_or_create_conversation(
    #     mock_db, "conv123", mock_user.id
    # )

    # Assertions would go here
    pass


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
