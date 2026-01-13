import os
import json
import base64
import google.generativeai as genai
from pdf2image import convert_from_path
import tempfile
from io import BytesIO
from typing import List, Dict, Any
from services.image_cropper import crop_multiple_images_from_page


def load_api_key():
    # Attempt to load from environment variable first
    api_key = os.getenv("GEMINI_API_KEY")
    if api_key:
        return api_key.strip('"').strip("'")

    # Fallback to .env.local for local development if not set in env
    env_path = os.path.join(os.getcwd(), ".env.local")
    if os.path.exists(env_path):
        with open(env_path, "r") as f:
            for line in f:
                if line.strip() and not line.startswith("#"):
                    parts = line.strip().split("=", 1)
                    if len(parts) == 2 and parts[0].strip() == "GEMINI_API_KEY":
                        return parts[1].strip().strip('"').strip("'")

    raise ValueError("GEMINI_API_KEY not found in environment or .env.local")


def image_to_base64(image) -> str:
    """Convert PIL Image to base64 string"""
    buffered = BytesIO()
    image.save(buffered, format="PNG")
    img_str = base64.b64encode(buffered.getvalue()).decode("utf-8")
    return img_str


def extract_problems_from_page(model, image, page_num: int) -> List[Dict[str, Any]]:
    """
    Extracts math problems from an image using Gemini API in JSON format.
    Expects the model to return a list of problems with LaTeX math.
    Returns a list of dictionaries with problem info and bounding boxes.
    """
    prompt = """
    이 이미지에서 수학 문제들을 식별하고 추출해줘.
    출력 형식은 반드시 valid JSON array여야 해.
    각 문제(problem)는 다음 필드를 가져야 한다:
    - problem_number: 문제 번호 (예: "1", "2-1")
    - question: 문제 내용 (수식은 $...$ 형태의 LaTeX로 표현, 줄바꿈은 \\n)
    - options: 객관식 보기 리스트 (선지 텍스트). 주관식이면 빈 리스트 [].
    - answer: 정답 (확인 가능하면). 없으면 null.
    - bbox: 문제 영역의 bounding box [x1, y1, x2, y2] (픽셀 좌표, 왼쪽상단-오른쪽하단)

    주의:
    - 문제집의 페이지 번호나 머리말/꼬리말은 제외해.
    - 문제 내용에 있는 그림은 설명으로 묘사하거나 '[그림]'으로 표시해.
    - bbox는 해당 문제가 위치한 영역을 정확히 표시해줘.
    """

    try:
        response = model.generate_content(
            [prompt, image],
            generation_config={"response_mime_type": "application/json"},
        )
        content_text = response.text

        # Clean up markdown code blocks if present
        if content_text.startswith("```json"):
            content_text = content_text[7:]
        if content_text.startswith("```"):
            content_text = content_text[3:]
        if content_text.endswith("```"):
            content_text = content_text[:-3]

        content_text = content_text.strip()

        problems = json.loads(content_text)
        return problems

    except Exception as e:
        print(f"First attempt to parse JSON failed for page {page_num}: {e}")
        # Try to clean common JSON issues
        try:
            # Remove invalid control characters (keep newlines and tabs if properly escaped)
            # But the error usually comes from unescaped control chars.
            # We can try to use strict=False
            problems = json.loads(content_text, strict=False)
            return problems
        except Exception as e2:
            print(f"Second attempt (strict=False) failed: {e2}")
            # Last resort: simplistic regex or return error
            # For now, return empty and log error
            print(f"Error extracting from page {page_num}: {e}")
            return []


def process_pdf(pdf_path: str, max_pages: int = 3) -> Dict[str, Any]:
    """
    Process PDF and return problems with page images.
    Returns dict with 'problems' list and 'page_images' list.
    """
    try:
        api_key = load_api_key()
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-2.0-flash")

        try:
            images = convert_from_path(pdf_path)
        except Exception as e:
            print(f"Error converting PDF to images: {e}")
            raise e

        # Convert page images to base64
        page_images_base64 = []
        for image in images[:max_pages]:
            page_images_base64.append(image_to_base64(image))

        all_problems = []
        for i, image in enumerate(images[:max_pages]):
            page_problems = extract_problems_from_page(model, image, i + 1)

            # Add page number and page image index to each problem
            for problem in page_problems:
                problem["page_number"] = i + 1
                problem["page_image_index"] = i

            # Crop images for problems with bbox
            if page_problems:
                cropped_images = crop_multiple_images_from_page(image, page_problems)

                # Add cropped images to problems
                for problem, cropped_img_base64 in zip(page_problems, cropped_images):
                    problem["cropped_image"] = cropped_img_base64

                all_problems.extend(page_problems)

        return {"problems": all_problems, "page_images": page_images_base64}

    except Exception as e:
        print(f"An error occurred during processing: {e}")
        raise e
