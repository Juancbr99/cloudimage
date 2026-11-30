
import pytest
from PIL import Image
from backend.utils import validators

from backend.services.image_service import (
    extract_metadata,
    resize_image,
    generate_thumbnail,
    process_image
)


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



def test_resize_large_image(tmp_path):

    image_path = tmp_path / "laptop.jpg"
    output_directory = tmp_path / "output"

    Image.new("RGB", (2400, 1800)).save(image_path)

    result = resize_image(
        str(image_path),
        str(output_directory)
    )

    with Image.open(result) as image:

        assert image.size == (1200, 900)
        assert image.format == "JPEG"


def test_resize_small_image(tmp_path):

    image_path = tmp_path / "headphones.jpg"
    output_directory = tmp_path / "output"

    Image.new("RGB", (500, 500)).save(image_path)

    original_bytes = image_path.read_bytes()

    result = resize_image(
        str(image_path),
        str(output_directory)
    )

    with Image.open(result) as image:

        assert image.size == (500, 500)

    assert result.stat().st_size <= image_path.stat().st_size

    assert image_path.read_bytes() == original_bytes



def test_generate_thumbnail(tmp_path):

    image_path = tmp_path / "product.png"
    output_directory = tmp_path / "output"

    Image.new(
        "RGBA",
        (1200, 800),
        (255, 0, 0, 0)
    ).save(image_path)

    result = generate_thumbnail(
        str(image_path),
        str(output_directory)
    )

    with Image.open(result) as image:

        assert image.size == (300, 200)
        assert image.mode == "RGBA"
        assert image.getpixel((0, 0))[3] == 0

    assert result.name == "product.png.thumbnail.png"



def test_image_orientation(tmp_path):

    image_path = tmp_path / "product.jpg"
    output_directory = tmp_path / "output"

    exif = Image.Exif()
    exif[274] = 6

    Image.new("RGB", (600, 400)).save(
        image_path,
        exif=exif
    )

    result = resize_image(
        str(image_path),
        str(output_directory)
    )

    with Image.open(result) as image:

        assert image.size == (400, 600)
        assert image.getexif().get(274, 1) == 1



def test_process_image(tmp_path):

    image_path = tmp_path / "smartwatch.jpg"
    output_directory = tmp_path / "output"

    Image.new("RGB", (1500, 1500)).save(image_path)

    result = process_image(
        str(image_path),
        str(output_directory)
    )

    assert result["status"] == "completed"

    assert result["original"]["width"] == 1500
    assert result["optimized"]["width"] == 1200
    assert result["thumbnail"]["width"] == 300

    optimized_file = (
        output_directory
        / result["optimized"]["filename"]
    )

    thumbnail_file = (
        output_directory
        / result["thumbnail"]["filename"]
    )

    assert optimized_file.exists()
    assert thumbnail_file.exists()

    original_bytes = result["original"]["size_bytes"]
    optimized_bytes = result["optimized"]["size_bytes"]

    assert result["statistics"]["bytes_saved"] == (
        original_bytes - optimized_bytes
    )



def test_process_invalid_image(tmp_path):

    image_path = tmp_path / "fake.jpg"
    output_directory = tmp_path / "output"

    image_path.write_text("Invalid image")

    with pytest.raises(ImageValidationError):

        process_image(
            str(image_path),
            str(output_directory)
        )

    assert not output_directory.exists()



def test_file_size_limit(tmp_path, monkeypatch):

    image_path = tmp_path / "product.jpg"

    Image.new("RGB", (500, 500)).save(image_path)

    monkeypatch.setattr(
        validators,
        "MAX_FILE_SIZE",
        100
    )

    with pytest.raises(
        ImageValidationError,
        match="maximum file size"
    ):

        validate_image(str(image_path))


def test_image_resolution_limit(tmp_path, monkeypatch):

    image_path = tmp_path / "product.png"

    Image.new("RGB", (500, 500)).save(image_path)

    monkeypatch.setattr(
        validators,
        "MAX_PIXELS",
        100_000
    )

    with pytest.raises(
        ImageValidationError,
        match="resolution exceeds"
    ):

        validate_image(str(image_path))


