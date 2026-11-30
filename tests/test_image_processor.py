
import json

from backend.functions.image_processor import (
    extract_s3_objects,
    lambda_handler
)


def create_s3_notification():

    return {
        "Records": [
            {
                "eventName": "ObjectCreated:Put",
                "s3": {
                    "bucket": {
                        "name": "cloudimage-originals"
                    },
                    "object": {
                        "key": "products/smart+watch.jpg",
                        "size": 98501,
                        "sequencer": "001ABC",
                        "eTag": "abc123"
                    }
                }
            }
        ]
    }


def test_extract_s3_objects():

    notification = create_s3_notification()

    result = extract_s3_objects(
        json.dumps(notification)
    )

    assert len(result) == 1

    assert result[0]["bucket"] == "cloudimage-originals"

    assert result[0]["key"] == "products/smart watch.jpg"

    assert result[0]["size_bytes"] == 98501

    assert result[0]["etag"] == "abc123"


def test_s3_test_event():

    notification = {
        "Event": "s3:TestEvent"
    }

    result = extract_s3_objects(
        json.dumps(notification)
    )

    assert result == []


def test_lambda_handler():

    notification = create_s3_notification()

    event = {
        "Records": [
            {
                "messageId": "message-001",
                "body": json.dumps(notification)
            }
        ]
    }

    result = lambda_handler(event, None)

    assert result["status"] == "preview"

    assert result["objects_received"] == 1

    assert result["objects"][0]["key"] == (
        "products/smart watch.jpg"
    )
