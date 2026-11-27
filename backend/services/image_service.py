from PIL import Image
from pathlib import Path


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