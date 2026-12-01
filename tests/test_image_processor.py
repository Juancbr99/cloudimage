
import json

from unittest.mock import Mock

from backend.functions import image_processor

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



def test_lambda_handler(monkeypatch):

    monkeypatch.setenv(
        "ORIGINAL_BUCKET",
        "cloudimage-originals"
    )

    monkeypatch.setenv(
        "PROCESSED_BUCKET",
        "cloudimage-processed"
    )

    monkeypatch.setenv(
        "METADATA_TABLE",
        "cloudimage-metadata"
    )

    monkeypatch.setenv(
        "NOTIFICATION_TOPIC_ARN",
        "test-topic"
    )

    s3_client = Mock()
    sns_client = Mock()
    dynamodb = Mock()

    monkeypatch.setattr(
        image_processor.boto3,
        "client",
        Mock(side_effect=[s3_client, sns_client])
    )

    monkeypatch.setattr(
        image_processor.boto3,
        "resource",
        Mock(return_value=dynamodb)
    )

    processor = Mock(return_value={
        "image_id": "img-001",
        "status": "completed"
    })

    monkeypatch.setattr(
        image_processor,
        "process_event_object",
        processor
    )

    event = {
        "Records": [
            {
                "messageId": "message-001",
                "body": json.dumps(
                    create_s3_notification()
                )
            }
        ]
    }

    result = lambda_handler(event, None)

    assert result == {
        "batchItemFailures": []
    }

    processor.assert_called_once()

    dynamodb.Table.assert_called_once_with(
        "cloudimage-metadata"
    )



def test_partial_batch_failure(monkeypatch):

    processor = Mock(side_effect=[
        {"image_id": "img-001"},
        RuntimeError("Processing error"),
        {"image_id": "img-003"}
    ])

    monkeypatch.setattr(
        image_processor,
        "process_event_object",
        processor
    )

    event = {
        "Records": [
            {
                "messageId": f"message-{number}",
                "body": json.dumps(
                    create_s3_notification()
                )
            }
            for number in range(1, 4)
        ]
    }

    result = image_processor.handle_sqs_event(
        event,
        s3_client=Mock(),
        table=Mock(),
        sns_client=Mock(),
        original_bucket="cloudimage-originals",
        processed_bucket="cloudimage-processed",
        topic_arn="test-topic"
    )

    assert result == {
        "batchItemFailures": [
            {"itemIdentifier": "message-2"}
        ]
    }

    assert processor.call_count == 3



def test_handler_s3_test_event(monkeypatch):

    processor = Mock()

    monkeypatch.setattr(
        image_processor,
        "process_event_object",
        processor
    )

    event = {
        "Records": [
            {
                "messageId": "message-001",
                "body": json.dumps({
                    "Event": "s3:TestEvent"
                })
            }
        ]
    }

    result = image_processor.handle_sqs_event(
        event,
        s3_client=Mock(),
        table=Mock(),
        sns_client=Mock(),
        original_bucket="cloudimage-originals",
        processed_bucket="cloudimage-processed",
        topic_arn="test-topic"
    )

    assert result == {
        "batchItemFailures": []
    }

    processor.assert_not_called()


def test_reject_unexpected_bucket(monkeypatch):

    processor = Mock()

    monkeypatch.setattr(
        image_processor,
        "process_event_object",
        processor
    )

    notification = create_s3_notification()

    notification["Records"][0]["s3"]["bucket"]["name"] = (
        "unknown-bucket"
    )

    event = {
        "Records": [
            {
                "messageId": "message-001",
                "body": json.dumps(notification)
            }
        ]
    }

    result = image_processor.handle_sqs_event(
        event,
        s3_client=Mock(),
        table=Mock(),
        sns_client=Mock(),
        original_bucket="cloudimage-originals",
        processed_bucket="cloudimage-processed",
        topic_arn="test-topic"
    )

    assert result == {
        "batchItemFailures": [
            {"itemIdentifier": "message-001"}
        ]
    }

    processor.assert_not_called()
