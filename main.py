
import json
from pathlib import Path

from backend.services.image_service import extract_metadata
from backend.utils.validators import (
    validate_image,
    ImageValidationError
)


def main():

    input_directory = Path("assets/input")

    print("CloudImage - Product Image Processor")

    for image_path in sorted(input_directory.iterdir()):

        if not image_path.is_file():
            continue

        print("-" * 50)

        try:

            validate_image(str(image_path))

            metadata = extract_metadata(str(image_path))

            print(json.dumps(metadata, indent=4))

        except (ImageValidationError, OSError) as error:

            print(f"File rejected: {image_path.name}")
            print(f"Reason: {error}")


if __name__ == "__main__":
    main()

