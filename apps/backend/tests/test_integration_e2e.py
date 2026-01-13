"""
End-to-End Integration Tests for SPEC-001 (TASK-006)
Tests the complete pipeline: upload → extract → crop → display
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from PIL import Image
from io import BytesIO
import time


class TestEndToEndIntegration:
    """Test complete image cropping pipeline from upload to response"""

    @pytest.fixture
    def client(self):
        """Create test client"""
        from main import app

        return TestClient(app)

    @pytest.fixture
    def sample_pdf_bytes(self):
        """Create sample PDF file bytes"""
        return b"%PDF-1.4\n1 0 obj\n<<\n/Type /Catalog\n/Pages 2 0 R\n>>\nendobj\n2 0 obj\n<<\n/Type /Pages\n/Count 1\n/Kids [3 0 R]\n>>\nendobj\n3 0 obj\n<<\n/Type /Page\n/Parent 2 0 R\n/MediaBox [0 0 612 792]\n>>\nendobj\nxref\n0 4\n0000000000 65535 f\n0000000009 00000 n\n0000000056 00000 n\n0000000115 00000 n\ntrailer\n<<\n/Size 4\n/Root 1 0 R\n>>\nstartxref\n201\n%%EOF"

    def test_complete_pipeline_upload_to_cropped_images(self, client, sample_pdf_bytes):
        """
        E2E Test: Verify complete pipeline from PDF upload to cropped images
        1. Upload PDF
        2. Extract problems with bbox from Gemini
        3. Crop images using bbox
        4. Return cropped images in response
        """
        # Mock sample data simulating Gemini response
        mock_problems = [
            {
                "problem_number": "1",
                "question": "Solve for x: $2x + 3 = 7$",
                "options": ["x = 2", "x = 3", "x = 4"],
                "answer": "x = 2",
                "page_number": 1,
                "page_image_index": 0,
                "bbox": [100, 100, 400, 300],
            },
            {
                "problem_number": "2",
                "question": "What is $2 + 2$?",
                "options": [],
                "answer": "4",
                "page_number": 1,
                "page_image_index": 0,
                "bbox": [100, 350, 400, 500],
            },
        ]

        with patch("services.gemini_extractor.convert_from_path") as mock_convert:
            # Create a mock page image (white 800x600)
            mock_img = Image.new("RGB", (800, 600), color="white")
            mock_convert.return_value = [mock_img]

            with patch(
                "services.gemini_extractor.extract_problems_from_page"
            ) as mock_extract:
                # Mock Gemini to return problems with bbox
                mock_extract.return_value = mock_problems

                # Step 1: Upload PDF
                response = client.post(
                    "/api/upload",
                    files={"file": ("test.pdf", sample_pdf_bytes, "application/pdf")},
                )

                # Step 2: Verify response
                assert response.status_code == 200
                data = response.json()

                # Step 3: Check response structure
                assert "problems" in data
                assert "page_images" in data
                assert len(data["problems"]) == 2
                assert len(data["page_images"]) == 1

                # Step 4: Verify each problem has cropped_image
                for i, problem in enumerate(data["problems"]):
                    assert "cropped_image" in problem
                    assert problem["cropped_image"] is not None
                    assert isinstance(problem["cropped_image"], str)
                    assert len(problem["cropped_image"]) > 0

                    # Verify it's valid base64
                    import base64

                    decoded = base64.b64decode(problem["cropped_image"])
                    assert len(decoded) > 0

                    # Verify problem structure
                    assert (
                        problem["problem_number"] == mock_problems[i]["problem_number"]
                    )
                    assert problem["question"] == mock_problems[i]["question"]
                    assert problem["bbox"] == mock_problems[i]["bbox"]
                    assert problem["page_number"] == 1
                    assert problem["page_image_index"] == 0

    def test_backward_compatibility_old_problems_without_bbox(
        self, client, sample_pdf_bytes
    ):
        """
        E2E Test: Verify backward compatibility
        Old problems without bbox should still work (cropped_image = None)
        """
        # Mock old-style problems without bbox
        mock_old_problems = [
            {
                "problem_number": "1",
                "question": "Old problem without bbox",
                "options": [],
                "answer": None,
                "page_number": 1,
                "page_image_index": 0,
            }
        ]

        with patch("services.gemini_extractor.convert_from_path") as mock_convert:
            mock_img = Image.new("RGB", (800, 600), color="white")
            mock_convert.return_value = [mock_img]

            with patch(
                "services.gemini_extractor.extract_problems_from_page"
            ) as mock_extract:
                mock_extract.return_value = mock_old_problems

                response = client.post(
                    "/api/upload",
                    files={"file": ("test.pdf", sample_pdf_bytes, "application/pdf")},
                )

                assert response.status_code == 200
                data = response.json()

                # Verify problem exists
                assert len(data["problems"]) == 1
                problem = data["problems"][0]

                # Verify cropped_image is None (no bbox provided)
                assert problem["cropped_image"] is None
                assert problem["question"] == "Old problem without bbox"

    def test_mixed_problems_some_with_bbox_some_without(self, client, sample_pdf_bytes):
        """
        E2E Test: Handle mixed problems (some with bbox, some without)
        """
        # Mock mixed problems
        mock_mixed_problems = [
            {
                "problem_number": "1",
                "question": "Problem with bbox",
                "options": [],
                "answer": None,
                "page_number": 1,
                "page_image_index": 0,
                "bbox": [100, 100, 400, 300],
            },
            {
                "problem_number": "2",
                "question": "Problem without bbox",
                "options": [],
                "answer": None,
                "page_number": 1,
                "page_image_index": 0,
            },
            {
                "problem_number": "3",
                "question": "Another problem with bbox",
                "options": [],
                "answer": None,
                "page_number": 1,
                "page_image_index": 0,
                "bbox": [100, 350, 400, 500],
            },
        ]

        with patch("services.gemini_extractor.convert_from_path") as mock_convert:
            mock_img = Image.new("RGB", (800, 600), color="white")
            mock_convert.return_value = [mock_img]

            with patch(
                "services.gemini_extractor.extract_problems_from_page"
            ) as mock_extract:
                mock_extract.return_value = mock_mixed_problems

                response = client.post(
                    "/api/upload",
                    files={"file": ("test.pdf", sample_pdf_bytes, "application/pdf")},
                )

                assert response.status_code == 200
                data = response.json()

                # Verify all 3 problems
                assert len(data["problems"]) == 3

                # Problem 1: has bbox, should have cropped_image
                assert data["problems"][0]["cropped_image"] is not None

                # Problem 2: no bbox, should have None
                assert data["problems"][1]["cropped_image"] is None

                # Problem 3: has bbox, should have cropped_image
                assert data["problems"][2]["cropped_image"] is not None

    def test_error_handling_bbox_outside_image_bounds(self, client, sample_pdf_bytes):
        """
        E2E Test: Handle bbox outside image bounds gracefully
        """
        # Mock problem with bbox outside image bounds (but valid positive coordinates)
        mock_invalid_problem = [
            {
                "problem_number": "1",
                "question": "Problem with bbox outside image",
                "options": [],
                "answer": None,
                "page_number": 1,
                "page_image_index": 0,
                "bbox": [1000, 1000, 1500, 1500],  # Outside 800x600 image
            }
        ]

        with patch("services.gemini_extractor.convert_from_path") as mock_convert:
            mock_img = Image.new("RGB", (800, 600), color="white")
            mock_convert.return_value = [mock_img]

            with patch(
                "services.gemini_extractor.extract_problems_from_page"
            ) as mock_extract:
                mock_extract.return_value = mock_invalid_problem

                # Should not raise error, should handle gracefully
                response = client.post(
                    "/api/upload",
                    files={"file": ("test.pdf", sample_pdf_bytes, "application/pdf")},
                )

                # Response should be successful (error handling works)
                assert response.status_code == 200
                data = response.json()

                # Problem should be present even though cropping failed
                assert len(data["problems"]) == 1
                # cropped_image should be None due to invalid bbox
                assert data["problems"][0]["cropped_image"] is None
                # But problem data should still be intact
                assert (
                    data["problems"][0]["question"] == "Problem with bbox outside image"
                )
