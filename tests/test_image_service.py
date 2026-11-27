
import pytest
from PIL import Image

from backend.services.image_service import extract_metadata
from backend.utils.validators import (
    validate_image,
    ImageValidationError
)


def test_extract_metadata(tmp_path):

    image_path = tmp_path / "product.png"

    Image.new("RGBA", (800, 600)).save(image_path)

    metadata = extract_metadata(str(image_path))

    assert metadata["format"] == "PNG"
    assert metadata["width"] == 800
    assert metadata["height"] == 600
    assert metadata["has_transparency"] is True


def test_valid_image(tmp_path):

    image_path = tmp_path / "product.jpg"

    Image.new("RGB", (500, 500)).save(image_path)

    validate_image(str(image_path))


def test_invalid_file(tmp_path):

    file_path = tmp_path / "notes.txt"

    file_path.write_text("This is not an image")

    with pytest.raises(ImageValidationError):
        validate_image(str(file_path))


def test_fake_image(tmp_path):

    image_path = tmp_path / "fake.jpg"

    image_path.write_text("Invalid image content")

    with pytest.raises(ImageValidationError):
        validate_image(str(image_path))


def test_real_image_format(tmp_path):

    image_path = tmp_path / "product.jpg"

    Image.new("RGB", (500, 500)).save(
        image_path, format="PNG"
    )

    metadata = extract_metadata(str(image_path))

    assert metadata["format"] == "PNG"
