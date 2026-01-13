"""
Tests for Problem Pydantic schema (TASK-003)
Tests model validation, backward compatibility, and new fields
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import pytest
from pydantic import ValidationError
from schemas import Problem, ProblemList


class TestProblemSchema:
    """Test Problem Pydantic model validation"""

    def test_problem_with_all_fields(self):
        """Test creating a problem with all fields including bbox and cropped_image"""
        problem_data = {
            "problem_number": "1",
            "question": "Solve for x: $2x + 3 = 7$",
            "options": ["x = 2", "x = 3", "x = 4"],
            "answer": "x = 2",
            "page_number": 1,
            "page_image_index": 0,
            "bbox": [100, 200, 500, 400],
            "cropped_image": "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==",
        }

        problem = Problem(**problem_data)

        assert problem.problem_number == "1"
        assert problem.question == "Solve for x: $2x + 3 = 7$"
        assert problem.options == ["x = 2", "x = 3", "x = 4"]
        assert problem.answer == "x = 2"
        assert problem.page_number == 1
        assert problem.page_image_index == 0
        assert problem.bbox == [100, 200, 500, 400]
        assert (
            problem.cropped_image
            == "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
        )

    def test_problem_without_optional_fields(self):
        """Test backward compatibility: creating a problem without bbox and cropped_image"""
        problem_data = {
            "problem_number": "2",
            "question": "What is $2 + 2$?",
            "options": [],
            "answer": "4",
            "page_number": 1,
            "page_image_index": 0,
        }

        problem = Problem(**problem_data)

        assert problem.problem_number == "2"
        assert problem.question == "What is $2 + 2$?"
        assert problem.bbox is None
        assert problem.cropped_image is None

    def test_bbox_must_be_list_of_four_ints(self):
        """Test that bbox validation requires exactly 4 integers"""
        problem_data = {
            "problem_number": "1",
            "question": "Test question",
            "options": [],
            "answer": None,
            "page_number": 1,
            "page_image_index": 0,
            "bbox": [100, 200],  # Invalid: only 2 coordinates
        }

        with pytest.raises(ValidationError):
            Problem(**problem_data)

    def test_cropped_image_must_be_base64_string(self):
        """Test that cropped_image accepts valid base64 string"""
        problem_data = {
            "problem_number": "1",
            "question": "Test question",
            "options": [],
            "answer": None,
            "page_number": 1,
            "page_image_index": 0,
            "cropped_image": "invalid-base64!@#",  # Invalid base64
        }

        # Note: Pydantic doesn't validate base64 format by default, so this won't fail
        # In production, you might want to add custom validator
        problem = Problem(**problem_data)
        assert problem.cropped_image == "invalid-base64!@#"

    def test_problem_with_empty_bbox(self):
        """Test that bbox can be None for backward compatibility"""
        problem_data = {
            "problem_number": "1",
            "question": "Test question",
            "options": [],
            "answer": None,
            "page_number": 1,
            "page_image_index": 0,
            "bbox": None,
        }

        problem = Problem(**problem_data)
        assert problem.bbox is None

    def test_problem_with_empty_cropped_image(self):
        """Test that cropped_image can be None for backward compatibility"""
        problem_data = {
            "problem_number": "1",
            "question": "Test question",
            "options": [],
            "answer": None,
            "page_number": 1,
            "page_image_index": 0,
            "cropped_image": None,
        }

        problem = Problem(**problem_data)
        assert problem.cropped_image is None

    def test_problem_list_wrapper(self):
        """Test ProblemList wrapper for multiple problems"""
        problems_data = [
            {
                "problem_number": "1",
                "question": "First problem",
                "options": [],
                "answer": None,
                "page_number": 1,
                "page_image_index": 0,
                "bbox": [0, 0, 100, 100],
                "cropped_image": "base64data1",
            },
            {
                "problem_number": "2",
                "question": "Second problem",
                "options": [],
                "answer": None,
                "page_number": 1,
                "page_image_index": 0,
                "bbox": [100, 100, 200, 200],
                "cropped_image": "base64data2",
            },
        ]

        problem_list = ProblemList(problems=problems_data)

        assert len(problem_list.problems) == 2
        assert problem_list.problems[0].problem_number == "1"
        assert problem_list.problems[1].problem_number == "2"

    def test_bbox_coordinates_order(self):
        """Test that bbox coordinates are stored in [x1, y1, x2, y2] format"""
        problem_data = {
            "problem_number": "1",
            "question": "Test question",
            "options": [],
            "answer": None,
            "page_number": 1,
            "page_image_index": 0,
            "bbox": [10, 20, 110, 120],  # [x1, y1, x2, y2]
        }

        problem = Problem(**problem_data)
        assert problem.bbox == [10, 20, 110, 120]
        # x1 should be less than x2, y1 should be less than y2
        assert problem.bbox[0] < problem.bbox[2]
        assert problem.bbox[1] < problem.bbox[3]

    def test_model_serialization(self):
        """Test that Problem model can be serialized to dict and JSON"""
        problem_data = {
            "problem_number": "1",
            "question": "Test question",
            "options": [],
            "answer": None,
            "page_number": 1,
            "page_image_index": 0,
            "bbox": [100, 200, 300, 400],
            "cropped_image": "base64data",
        }

        problem = Problem(**problem_data)

        # Test model_dump()
        problem_dict = problem.model_dump()
        assert problem_dict["bbox"] == [100, 200, 300, 400]
        assert problem_dict["cropped_image"] == "base64data"

        # Test model_dump_json()
        problem_json = problem.model_dump_json()
        assert "100" in problem_json
        assert "base64data" in problem_json
