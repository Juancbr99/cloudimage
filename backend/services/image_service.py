from PIL import Image, ImageOps
from pathlib import Path
from io import BytesIO
from backend.utils.validators import validate_image

def extract_metadata(image_path: str) -> dict:

    path = Path(image_path)

    with Image.open(path) as image:

        metadata = {
            "filename": path.name,
            "format": image.format,
            "width": image.width,
            "height": image.height,
            "mode": image.mode,
            "size_bytes": path.stat().st_size,
            "has_transparency": (
                "A" in image.getbands()
                or "transparency" in image.info
            )
        }

        return metadata



def resize_image(
    image_path: str,
    output_directory: str,
    max_size: tuple[int, int] = (1200, 1200),
    *,
    suffix: str = "optimized"
) -> Path:

    source = Path(image_path)
    output = Path(output_directory)

    output.mkdir(parents=True, exist_ok=True)

    extensions = {
        "JPEG": ".jpg",
        "PNG": ".png",
        "WEBP": ".webp"
    }

    compression_options = {
        "JPEG": {
            "quality": 75,
            "optimize": True
        },
        "PNG": {
            "optimize": True
        },
        "WEBP": {
            "quality": 80,
            "method": 4
        }
    }

    with Image.open(source) as image:

        original_format = image.format
        original_size = image.size
        original_orientation = image.getexif().get(274, 1)

        resized = ImageOps.exif_transpose(image)

        resized.thumbnail(
            max_size,
            Image.Resampling.LANCZOS
        )

        extension = extensions[original_format]

        output_path = output / (
            f"{source.name}.{suffix}{extension}"
)

        options = compression_options[original_format].copy()

        if image.info.get("icc_profile"):
            options["icc_profile"] = image.info["icc_profile"]

        with BytesIO() as buffer:

            resized.save(
                buffer,
                format=original_format,
                **options
            )

            optimized_data = buffer.getvalue()

        can_keep_original = (
            resized.size == original_size
            and original_orientation == 1
            and not getattr(image, "is_animated", False)
        )

        if (
            can_keep_original
            and len(optimized_data) >= source.stat().st_size
        ):
            output_path.write_bytes(source.read_bytes())

        else:
            output_path.write_bytes(optimized_data)

    return output_path



def generate_thumbnail(
    image_path: str,
    output_directory: str,
    max_size: tuple[int, int] = (300, 300)
) -> Path:

    return resize_image(
        image_path,
        output_directory,
        max_size,
        suffix="thumbnail"
    )


def process_image(
    image_path: str,
    output_directory: str
) -> dict:

    validate_image(image_path)

    original_metadata = extract_metadata(image_path)

    optimized_path = resize_image(
        image_path,
        output_directory
    )

    thumbnail_path = generate_thumbnail(
        image_path,
        output_directory
    )

    optimized_metadata = extract_metadata(
        str(optimized_path)
    )

    thumbnail_metadata = extract_metadata(
        str(thumbnail_path)
    )

    original_bytes = original_metadata["size_bytes"]
    optimized_bytes = optimized_metadata["size_bytes"]
    thumbnail_bytes = thumbnail_metadata["size_bytes"]

    saved_bytes = original_bytes - optimized_bytes

    reduction_percentage = (
        saved_bytes / original_bytes
    ) * 100

    thumbnail_reduction = (
        (original_bytes - thumbnail_bytes)
        / original_bytes
    ) * 100

    return {
        "status": "completed",
        "original": original_metadata,
        "optimized": optimized_metadata,
        "thumbnail": thumbnail_metadata,
        "statistics": {
            "bytes_saved": saved_bytes,
            "reduction_percentage": round(
                reduction_percentage, 2
            ),
            "thumbnail_reduction_percentage": round(
                thumbnail_reduction, 2
            )
        }
    }
