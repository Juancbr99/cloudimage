
import pytest

from io import BytesIO
from unittest.mock import Mock
from PIL import Image

from backend.services.s3_service import (
    process_s3_object,
    generate_image_id
)

from backend.utils.validators import (
    MAX_FILE_SIZE,
    ImageValidationError
)


def create_s3_object(size):

    return {
        "bucket": "cloudimage-originals",
        "key": "products/smartwatch.jpg",
        "size_bytes": size,
        "sequencer": "001ABC",
        "etag": "abc123"
    }


def test_process_s3_object():

    buffer = BytesIO()

    Image.new("RGB", (1500, 1500)).save(
        buffer,
        format="JPEG"
    )

    image_data = buffer.getvalue()

    s3_client = Mock()

    s3_client.get_object.return_value = {
        "Body": BytesIO(image_data),
        "ContentLength": len(image_data)
    }

    s3_object = create_s3_object(len(image_data))

    result = process_s3_object(
        s3_client,
        s3_object,
        "cloudimage-processed"
    )

    assert result["status"] == "completed"

    assert result["original"]["width"] == 1500
    assert result["optimized"]["width"] == 1200
    assert result["thumbnail"]["width"] == 300

    image_id = generate_image_id(s3_object)

    assert result["image_id"] == image_id

    s3_client.get_object.assert_called_once_with(
        Bucket="cloudimage-originals",
        Key="products/smartwatch.jpg",
        IfMatch='"abc123"'
    )

    assert s3_client.put_object.call_count == 2

    for call, variant, size in zip(
        s3_client.put_object.call_args_list,
        ("optimized", "thumbnail"),
        (1200, 300)
    ):

        arguments = call.kwargs

        assert arguments["Bucket"] == "cloudimage-processed"

        assert arguments["Key"] == f"{variant}/{image_id}.jpg"

        assert arguments["ContentType"] == "image/jpeg"

        with Image.open(BytesIO(arguments["Body"])) as image:

            assert image.size == (size, size)


def test_reject_oversized_s3_object():

    s3_client = Mock()

    s3_object = create_s3_object(MAX_FILE_SIZE + 1)

    with pytest.raises(ImageValidationError):

        process_s3_object(
            s3_client,
            s3_object,
            "cloudimage-processed"
        )

    s3_client.get_object.assert_not_called()
    s3_client.put_object.assert_not_called()


def test_reject_invalid_s3_image():

    invalid_data = b"This is not an image"

    s3_client = Mock()

    s3_client.get_object.return_value = {
        "Body": BytesIO(invalid_data),
        "ContentLength": len(invalid_data)
    }

    s3_object = create_s3_object(len(invalid_data))

    with pytest.raises(ImageValidationError):

        process_s3_object(
            s3_client,
            s3_object,
            "cloudimage-processed"
        )

    s3_client.put_object.assert_not_called()
