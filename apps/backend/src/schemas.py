"""
Pydantic schemas for data validation (TASK-003)
Defines Problem and ProblemList models with bbox and cropped_image support
"""
from typing import Optional, List
from pydantic import BaseModel, Field, field_validator, ConfigDict


class Problem(BaseModel):
    """
    Represents a single math problem extracted from a PDF.

    Attributes:
        problem_number: Problem identifier (e.g., "1", "2-1")
        question: Problem content with LaTeX math expressions
        options: Multiple choice options (empty list for subjective questions)
        answer: Correct answer if available, None otherwise
        page_number: Page number in the original PDF (1-indexed)
        page_image_index: Index of the page image in page_images array (0-indexed)
        bbox: Bounding box coordinates [x1, y1, x2, y2] in pixels (Optional)
        cropped_image: Base64-encoded cropped image of the problem (Optional)
    """

    problem_number: str = Field(..., description="Problem identifier")
    question: str = Field(..., description="Problem content with LaTeX")
    options: List[str] = Field(
        default_factory=list, description="Multiple choice options"
    )
    answer: Optional[str] = Field(None, description="Correct answer")
    page_number: int = Field(..., ge=1, description="Page number in PDF (1-indexed)")
    page_image_index: int = Field(..., ge=0, description="Page image index (0-indexed)")
    bbox: Optional[List[int]] = Field(None, description="Bounding box [x1, y1, x2, y2]")
    cropped_image: Optional[str] = Field(
        None, description="Base64-encoded cropped image"
    )

    @field_validator("bbox")
    @classmethod
    def validate_bbox(cls, v: Optional[List[int]]) -> Optional[List[int]]:
        """
        Validate that bbox has exactly 4 coordinates [x1, y1, x2, y2].

        Args:
            v: Bounding box coordinates

        Returns:
            Validated bbox or None

        Raises:
            ValueError: If bbox doesn't have exactly 4 elements
        """
        if v is not None:
            if len(v) != 4:
                raise ValueError(
                    "bbox must have exactly 4 coordinates [x1, y1, x2, y2]"
                )
            if not all(isinstance(coord, int) for coord in v):
                raise ValueError("All bbox coordinates must be integers")
        return v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "problem_number": "1",
                "question": "Solve for x: $2x + 3 = 7$",
                "options": ["x = 2", "x = 3", "x = 4"],
                "answer": "x = 2",
                "page_number": 1,
                "page_image_index": 0,
                "bbox": [100, 200, 500, 400],
                "cropped_image": "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==",
            }
        }
    )


class ProblemList(BaseModel):
    """
    Wrapper for a list of problems.

    Attributes:
        problems: List of Problem objects
    """

    problems: List[Problem] = Field(
        default_factory=list, description="List of extracted problems"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "problems": [
                    {
                        "problem_number": "1",
                        "question": "First problem",
                        "options": [],
                        "answer": None,
                        "page_number": 1,
                        "page_image_index": 0,
                        "bbox": [0, 0, 100, 100],
                        "cropped_image": "base64data1",
                    }
                ]
            }
        }
    )
