
import json
import hashlib

from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import closing

from backend.services.image_service import process_image

from backend.utils.validators import (
    MAX_FILE_SIZE,
    ImageValidationError
)


CONTENT_TYPES = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp"
}


def generate_image_id(s3_object: dict) -> str:

    identity = json.dumps([
        s3_object["bucket"],
        s3_object["key"],
        s3_object["sequencer"]
    ])

    return hashlib.sha256(
        identity.encode("utf-8")
    ).hexdigest()


def process_s3_object(
    s3_client,
    s3_object: dict,
    processed_bucket: str
) -> dict:

    image_id = generate_image_id(s3_object)

    bucket = s3_object["bucket"]
    key = s3_object["key"]

    if s3_object["size_bytes"] > MAX_FILE_SIZE:
        raise ImageValidationError(
            "Image exceeds maximum file size"
        )

    with TemporaryDirectory() as temp_directory:

        workspace = Path(temp_directory)

        source_path = workspace / "original"
        output_directory = workspace / "output"

        response = s3_client.get_object(
            Bucket=bucket,
            Key=key,
            IfMatch=f'"{s3_object["etag"]}"'
        )

        with closing(response["Body"]) as body:

            if response["ContentLength"] > MAX_FILE_SIZE:
                raise ImageValidationError(
                    "Image exceeds maximum file size"
                )

            image_data = body.read(MAX_FILE_SIZE + 1)

            if len(image_data) > MAX_FILE_SIZE:
                raise ImageValidationError(
                    "Image exceeds maximum file size"
                )

            if len(image_data) != response["ContentLength"]:
                raise OSError("Incomplete image download")

        source_path.write_bytes(image_data)

        result = process_image(
            str(source_path),
            str(output_directory)
        )

        result["image_id"] = image_id

        result["original"]["filename"] = key.rsplit("/", 1)[-1]
        result["original"]["bucket"] = bucket
        result["original"]["s3_key"] = key

        for variant in ("optimized", "thumbnail"):

            metadata = result[variant]

            file_path = (
                output_directory / metadata["filename"]
            )

            s3_key = (
                f"{variant}/{image_id}{file_path.suffix}"
            )

            s3_client.put_object(
                Bucket=processed_bucket,
                Key=s3_key,
                Body=file_path.read_bytes(),
                ContentType=CONTENT_TYPES[metadata["format"]]
            )

            metadata["bucket"] = processed_bucket
            metadata["s3_key"] = s3_key
            metadata["filename"] = s3_key.rsplit("/", 1)[-1]

        return result
