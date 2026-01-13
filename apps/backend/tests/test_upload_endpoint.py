"""
Integration tests for /api/upload endpoint with image cropping (TASK-004)
Tests that the upload endpoint integrates the cropping pipeline correctly
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch, MagicMock
import base64
from io import BytesIO
from PIL import Image


class TestUploadEndpointWithCropping:
    """Test /api/upload endpoint integration with image cropping"""

    @pytest.fixture
    def client(self):
        """Create test client"""
        from main import app

        return TestClient(app)

    @pytest.fixture
    def sample_pdf_bytes(self):
        """Create sample PDF file bytes"""
        # Minimal valid PDF header
        return b"%PDF-1.4\n1 0 obj\n<<\n/Type /Catalog\n/Pages 2 0 R\n>>\nendobj\n2 0 obj\n<<\n/Type /Pages\n/Count 1\n/Kids [3 0 R]\n>>\nendobj\n3 0 obj\n<<\n/Type /Page\n/Parent 2 0 R\n/MediaBox [0 0 612 792]\n>>\nendobj\nxref\n0 4\n0000000000 65535 f\n0000000009 00000 n\n0000000056 00000 n\n0000000115 00000 n\ntrailer\n<<\n/Size 4\n/Root 1 0 R\n>>\nstartxref\n201\n%%EOF"

    @pytest.fixture
    def mock_page_image(self):
        """Create a mock page image (white 800x600 image)"""
        img = Image.new("RGB", (800, 600), color="white")
        buffered = BytesIO()
        img.save(buffered, format="PNG")
        return base64.b64encode(buffered.getvalue()).decode("utf-8")

    @pytest.fixture
    def mock_cropped_image(self):
        """Create a mock cropped image (white 200x150 image)"""
        img = Image.new("RGB", (200, 150), color="white")
        buffered = BytesIO()
        img.save(buffered, format="PNG")
        return base64.b64encode(buffered.getvalue()).decode("utf-8")

    def test_upload_returns_cropped_images_for_problems_with_bbox(
        self, client, sample_pdf_bytes, mock_page_image, mock_cropped_image
    ):
        """Test that cropped images are included in response for problems with bbox"""
        mock_problems = [
            {
                "problem_number": "1",
                "question": "Test problem 1",
                "options": [],
                "answer": None,
                "page_number": 1,
                "page_image_index": 0,
                "bbox": [100, 100, 300, 250],
            },
            {
                "problem_number": "2",
                "question": "Test problem 2",
                "options": [],
                "answer": None,
                "page_number": 1,
                "page_image_index": 0,
                "bbox": [300, 200, 500, 350],
            },
        ]

        with patch("services.gemini_extractor.convert_from_path") as mock_convert:
            # Mock PDF to image conversion
            mock_img = Image.new("RGB", (800, 600), color="white")
            mock_convert.return_value = [mock_img]

            with patch(
                "services.gemini_extractor.extract_problems_from_page"
            ) as mock_extract:
                # Mock Gemini extraction
                mock_extract.return_value = mock_problems

                response = client.post(
                    "/api/upload",
                    files={"file": ("test.pdf", sample_pdf_bytes, "application/pdf")},
                )

                assert response.status_code == 200
                data = response.json()

                # Check that problems are returned
                assert "problems" in data
                assert len(data["problems"]) == 2

                # Check that cropped images are included
                for problem in data["problems"]:
                    assert "cropped_image" in problem
                    assert problem["cropped_image"] is not None
                    assert isinstance(problem["cropped_image"], str)
                    assert len(problem["cropped_image"]) > 0

                    # Verify it's valid base64
                    decoded = base64.b64decode(problem["cropped_image"])
                    assert len(decoded) > 0

    def test_upload_handles_problems_without_bbox(
        self, client, sample_pdf_bytes, mock_page_image
    ):
        """Test that problems without bbox are handled gracefully (cropped_image = None)"""
        mock_problems = [
            {
                "problem_number": "1",
                "question": "Test problem without bbox",
                "options": [],
                "answer": None,
                "page_number": 1,
                "page_image_index": 0,
                "bbox": None,
            }
        ]

        with patch("services.gemini_extractor.convert_from_path") as mock_convert:
            mock_img = Image.new("RGB", (800, 600), color="white")
            mock_convert.return_value = [mock_img]

            with patch(
                "services.gemini_extractor.extract_problems_from_page"
            ) as mock_extract:
                mock_extract.return_value = mock_problems

                response = client.post(
                    "/api/upload",
                    files={"file": ("test.pdf", sample_pdf_bytes, "application/pdf")},
                )

                assert response.status_code == 200
                data = response.json()

                assert len(data["problems"]) == 1
                assert data["problems"][0]["cropped_image"] is None

    def test_upload_includes_page_images(self, client, sample_pdf_bytes):
        """Test that page images are still included in response"""
        with patch("services.gemini_extractor.convert_from_path") as mock_convert:
            mock_img = Image.new("RGB", (800, 600), color="white")
            mock_convert.return_value = [mock_img]

            with patch(
                "services.gemini_extractor.extract_problems_from_page"
            ) as mock_extract:
                mock_extract.return_value = []

                response = client.post(
                    "/api/upload",
                    files={"file": ("test.pdf", sample_pdf_bytes, "application/pdf")},
                )

                assert response.status_code == 200
                data = response.json()

                # Check page_images are present
                assert "page_images" in data
                assert len(data["page_images"]) > 0
                assert isinstance(data["page_images"][0], str)

    def test_upload_performance_with_cropping(self, client, sample_pdf_bytes):
        """Test that cropping doesn't significantly slow down upload (should be < 2 seconds for single page)"""
        mock_problems = [
            {
                "problem_number": "1",
                "question": "Test problem",
                "options": [],
                "answer": None,
                "page_number": 1,
                "page_image_index": 0,
                "bbox": [100, 100, 300, 250],
            }
        ]

        with patch("services.gemini_extractor.convert_from_path") as mock_convert:
            mock_img = Image.new("RGB", (800, 600), color="white")
            mock_convert.return_value = [mock_img]

            with patch(
                "services.gemini_extractor.extract_problems_from_page"
            ) as mock_extract:
                mock_extract.return_value = mock_problems

                import time

                start_time = time.time()

                response = client.post(
                    "/api/upload",
                    files={"file": ("test.pdf", sample_pdf_bytes, "application/pdf")},
                )

                end_time = time.time()
                elapsed = end_time - start_time

                assert response.status_code == 200
                # Should complete in less than 2 seconds even with cropping
                assert (
                    elapsed < 2.0
                ), f"Upload with cropping took {elapsed:.2f}s, expected < 2.0s"

    def test_upload_rejects_non_pdf_files(self, client):
        """Test that non-PDF files are rejected"""
        response = client.post(
            "/api/upload", files={"file": ("test.txt", b"Not a PDF", "text/plain")}
        )

        assert response.status_code == 400
        assert "Invalid file type" in response.json()["detail"]
