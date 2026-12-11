
import json
import pytest

from decimal import Decimal
from unittest.mock import Mock

from backend.services import processing_service
from backend.services.s3_service import generate_image_id

from contextlib import nullcontext

def create_s3_object():

    return {
        "bucket": "cloudimage-originals",
        "key": "products/smartwatch.jpg",
        "size_bytes": 98501,
        "sequencer": "001ABC",
        "etag": "abc123"
    }


def create_result():

    return {
        "image_id": generate_image_id(
            create_s3_object()
        ),
        "status": "completed",
        "statistics": {
            "bytes_saved": 24798,
            "reduction_percentage": 25.18,
            "thumbnail_reduction_percentage": 88.75
        }
    }


@pytest.fixture(autouse=True)
def mock_processing_lock(monkeypatch):

    monkeypatch.setattr(
        processing_service,
        "processing_lock",
        lambda table, image_id: nullcontext()
    )


def test_process_new_image(monkeypatch):

    s3_client = Mock()
    table = Mock()
    sns_client = Mock()

    table.get_item.return_value = {}

    processor = Mock(return_value=create_result())

    monkeypatch.setattr(
        processing_service,
        "process_s3_object",
        processor
    )

    result = processing_service.process_event_object(
        s3_client,
        table,
        sns_client,
        create_s3_object(),
        "cloudimage-processed",
        "test-topic"
    )

    assert result["status"] == "completed"
    assert result["notification_published"] is True

    processor.assert_called_once()

    table.put_item.assert_called_once()
    sns_client.publish.assert_called_once()
    table.update_item.assert_called_once()

    saved_item = table.put_item.call_args.kwargs["Item"]

    assert isinstance(
        saved_item["statistics"]["reduction_percentage"],
        Decimal
    )

    message = json.loads(
        sns_client.publish.call_args.kwargs["Message"]
    )

    assert message["event"] == (
        "image.processing.completed"
    )

    assert message["image_id"] == result["image_id"]


def test_skip_processed_image(monkeypatch):

    s3_client = Mock()
    table = Mock()
    sns_client = Mock()

    existing = create_result()
    existing["notification_published"] = True

    table.get_item.return_value = {
        "Item": existing
    }

    processor = Mock()

    monkeypatch.setattr(
        processing_service,
        "process_s3_object",
        processor
    )

    result = processing_service.process_event_object(
        s3_client,
        table,
        sns_client,
        create_s3_object(),
        "cloudimage-processed",
        "test-topic"
    )

    assert result["notification_published"] is True

    processor.assert_not_called()
    table.put_item.assert_not_called()
    sns_client.publish.assert_not_called()


def test_retry_pending_notification(monkeypatch):

    s3_client = Mock()
    table = Mock()
    sns_client = Mock()

    existing = create_result()
    existing["notification_published"] = False

    table.get_item.return_value = {
        "Item": existing
    }

    processor = Mock()

    monkeypatch.setattr(
        processing_service,
        "process_s3_object",
        processor
    )

    sns_client.publish.side_effect = [
        RuntimeError("SNS unavailable"),
        {"MessageId": "message-001"}
    ]

    def execute():

        return processing_service.process_event_object(
            s3_client,
            table,
            sns_client,
            create_s3_object(),
            "cloudimage-processed",
            "test-topic"
        )

    with pytest.raises(RuntimeError):
        execute()

    table.update_item.assert_not_called()

    result = execute()

    assert result["notification_published"] is True

    processor.assert_not_called()
    table.put_item.assert_not_called()
    assert sns_client.publish.call_count == 2

    table.update_item.assert_called_once()
