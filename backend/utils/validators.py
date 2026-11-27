
from pathlib import Path
from PIL import Image


ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}

MAX_FILE_SIZE = 10 * 1024 * 1024

MAX_PIXELS = 20_000_000


class ImageValidationError(ValueError):
    pass


def validate_image(image_path: str) -> None:

    path = Path(image_path)

    try:

        if not path.is_file():
            raise ImageValidationError(
                "File does not exist"
            )

        if path.stat().st_size > MAX_FILE_SIZE:
            raise ImageValidationError(
                "Image exceeds maximum file size"
            )

        with Image.open(path) as image:

            if image.format not in ALLOWED_FORMATS:
                raise ImageValidationError(
                    "Unsupported image format"
                )

            if image.width * image.height > MAX_PIXELS:
                raise ImageValidationError(
                    "Image resolution exceeds the limit"
                )

            image.load()

    except (OSError, Image.DecompressionBombError) as error:

        raise ImageValidationError(
            "Invalid or corrupted image"
        ) from error
