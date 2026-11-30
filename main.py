import json
from pathlib import Path

from backend.services.image_service import process_image
from backend.utils.validators import ImageValidationError


def main():

    input_directory = Path("assets/input")
    output_directory = Path("assets/output")

    input_directory.mkdir(parents=True, exist_ok=True)

    print("CloudImage - Product Image Processor")

    for image_path in sorted(input_directory.iterdir()):

        if not image_path.is_file():
            continue

        print("-" * 50)

        try:

            result = process_image(
                str(image_path),
                str(output_directory)
            )

            print(json.dumps(result, indent=4))

        except ImageValidationError as error:

            print(f"File rejected: {image_path.name}")
            print(f"Reason: {error}")

        except OSError as error:

            print(f"Processing failed: {image_path.name}")
            print(f"Reason: {error}")


if __name__ == "__main__":
    main()
