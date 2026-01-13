"""
Test configuration for pytest
"""
import os
import sys
import pytest
from unittest.mock import patch

# Add src directory to Python path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))


# Mock the load_api_key function to avoid needing a real API key during tests
@pytest.fixture(autouse=True)
def mock_api_key():
    """Automatically mock load_api_key for all tests"""
    with patch("services.gemini_extractor.load_api_key") as mock_load:
        mock_load.return_value = "test_dummy_api_key_for_testing"
        yield
