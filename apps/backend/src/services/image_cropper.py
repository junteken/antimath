"""
이미지 자르기 서비스
bbox 좌표를 사용하여 페이지 이미지에서 문제 영역을 자르는 기능을 제공합니다.
"""

from PIL import Image
from io import BytesIO
import base64
from typing import List, Tuple, Union, Dict, Any, Optional
from collections.abc import Sequence


def crop_image(
    page_image: Image.Image,
    bbox: Union[List[int], Tuple[int, int, int, int], Sequence[int]],
) -> Image.Image:
    """
    bbox 좌표를 사용하여 페이지 이미지에서 특정 영역을 자릅니다.

    Args:
        page_image: 자를 원본 페이지 이미지 (PIL Image)
        bbox: bounding box 좌표 [x1, y1, x2, y2] 또는 (x1, y1, x2, y2)

    Returns:
        잘린 이미지 (PIL Image)

    Raises:
        ValueError: bbox가 유효하지 않은 경우
        TypeError: 입력 타입이 올바르지 않은 경우

    Examples:
        >>> img = Image.new('RGB', (1000, 1400))
        >>> cropped = crop_image(img, [100, 200, 800, 400])
        >>> assert cropped.size == (700, 200)
    """
    # 입력 타입 검증
    if not isinstance(page_image, Image.Image):
        raise TypeError(f"page_image는 PIL.Image여야 함: {type(page_image)}")

    # 시퀀스 타입 검증 (list, tuple 등)
    if not isinstance(bbox, (list, tuple)) or len(bbox) != 4:
        raise ValueError(f"bbox는 [x1, y1, x2, y2] 형식이어야 함: {bbox}")

    # bbox 좌표 추출
    x1, y1, x2, y2 = bbox

    # 음수 좌표 검증 (음수는 허용하지 않음)
    if x1 < 0 or y1 < 0 or x2 < 0 or y2 < 0:
        raise ValueError(f"bbox 좌표는 음수일 수 없음: [{x1}, {y1}, {x2}, {y2}]")

    # 이미지 크기 가져오기
    img_width, img_height = page_image.size

    # bbox 좌표 정규화 (x2 < x1 또는 y2 < y1인 경우 자동 교정)
    if x2 < x1:
        x1, x2 = x2, x1
    if y2 < y1:
        y1, y2 = y2, y1

    # 이미지 경계로 클리핑
    x1 = max(0, min(x1, img_width))
    y1 = max(0, min(y1, img_height))
    x2 = max(0, min(x2, img_width))
    y2 = max(0, min(y2, img_height))

    # 잘린 이미지 크기 계산
    crop_width = x2 - x1
    crop_height = y2 - y1

    # 유효하지 않은 bbox 검증
    if crop_width <= 0 or crop_height <= 0:
        raise ValueError(f"bbox 크기가 유효하지 않음: width={crop_width}, height={crop_height}")

    # 이미지 자르기 (PIL의 crop 메서드)
    # PIL.crop은 (left, upper, right, lower) 튜플을 사용
    cropped = page_image.crop((x1, y1, x2, y2))

    return cropped


def image_to_base64(image: Image.Image, format: str = "PNG") -> str:
    """
    PIL 이미지를 base64 문자열로 변환합니다.

    Args:
        image: 변환할 PIL 이미지
        format: 이미지 포맷 (기본값: "PNG")

    Returns:
        base64로 인코딩된 이미지 문자열
    """
    # 이미지를 바이트 스트림으로 변환
    buffered = BytesIO()
    image.save(buffered, format=format)

    # 바이트를 base64 문자열로 인코딩
    img_str = base64.b64encode(buffered.getvalue()).decode("utf-8")

    return img_str


def crop_and_encode(
    page_image: Image.Image, bbox: List[int], format: str = "PNG"
) -> str:
    """
    이미지를 자르고 base64로 인코딩하는 편의 함수입니다.

    Args:
        page_image: 자를 원본 페이지 이미지
        bbox: bounding box 좌표 [x1, y1, x2, y2]
        format: 이미지 포맷 (기본값: "PNG")

    Returns:
        base64로 인코딩된 잘린 이미지 문자열
    """
    cropped = crop_image(page_image, bbox)
    return image_to_base64(cropped, format=format)


def crop_multiple_images_from_page(
    image: Image.Image, problems: List[Dict[str, Any]]
) -> List[Optional[str]]:
    """
    Crop multiple problem images from a single page image.

    Args:
        image: PIL Image object of the full page
        problems: List of problem dictionaries, each containing optional 'bbox' field

    Returns:
        List of base64-encoded cropped images (None for problems without bbox or with errors)
    """

    cropped_images = []

    for problem in problems:
        bbox = problem.get("bbox")

        if bbox is not None:
            try:
                # Crop the image for this problem
                cropped_base64 = crop_and_encode(image, bbox)
                cropped_images.append(cropped_base64)
            except Exception as e:
                # Handle cropping errors gracefully (e.g., invalid bbox)
                print(
                    f"Warning: Failed to crop image for problem {problem.get('problem_number', 'unknown')}: {e}"
                )
                cropped_images.append(None)
        else:
            # No bbox for this problem
            cropped_images.append(None)

    return cropped_images
