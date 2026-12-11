import json
import boto3
import pytest

from botocore.exceptions import ClientError
from unittest.mock import Mock
from backend.services import processing_service

from io import BytesIO
from urllib.parse import quote_plus
from PIL import Image
from moto import mock_aws

from backend.functions.image_processor import lambda_handler

from backend.services import lock_service

from backend.services.s3_service import generate_image_id

from backend.functions.image_processor import extract_s3_objects



REGION = "us-east-2"

ORIGINAL_BUCKET = "cloudimage-originals"

PROCESSED_BUCKET = "cloudimage-processed"

TABLE_NAME = "cloudimage-metadata"


@pytest.fixture
def aws_environment(monkeypatch):

    monkeypatch.setenv("AWS_DEFAULT_REGION", REGION)

    monkeypatch.delenv("AWS_PROFILE", raising=False)
    monkeypatch.delenv("AWS_DEFAULT_PROFILE", raising=False)

    with mock_aws():

        s3 = boto3.client("s3", region_name=REGION)

        dynamodb = boto3.resource(
            "dynamodb",
            region_name=REGION
        )

        sns = boto3.client("sns", region_name=REGION)

        sqs = boto3.client("sqs", region_name=REGION)

        for bucket in (ORIGINAL_BUCKET, PROCESSED_BUCKET):

            s3.create_bucket(
                Bucket=bucket,
                CreateBucketConfiguration={
                    "LocationConstraint": REGION
                }
            )

        table = dynamodb.create_table(
            TableName=TABLE_NAME,
            KeySchema=[
                {
                    "AttributeName": "image_id",
                    "KeyType": "HASH"
                }
            ],
            AttributeDefinitions=[
                {
                    "AttributeName": "image_id",
                    "AttributeType": "S"
                }
            ],
            BillingMode="PAY_PER_REQUEST"
        )

        topic = sns.create_topic(
            Name="cloudimage-notifications"
        )

        topic_arn = topic["TopicArn"]

        queue = sqs.create_queue(
            QueueName="cloudimage-test-notifications"
        )

        queue_url = queue["QueueUrl"]

        attributes = sqs.get_queue_attributes(
            QueueUrl=queue_url,
            AttributeNames=["QueueArn"]
        )

        queue_arn = attributes["Attributes"]["QueueArn"]

        sns.subscribe(
            TopicArn=topic_arn,
            Protocol="sqs",
            Endpoint=queue_arn
        )

        monkeypatch.setenv(
            "ORIGINAL_BUCKET",
            ORIGINAL_BUCKET
        )

        monkeypatch.setenv(
            "PROCESSED_BUCKET",
            PROCESSED_BUCKET
        )

        monkeypatch.setenv(
            "METADATA_TABLE",
            TABLE_NAME
        )

        monkeypatch.setenv(
            "NOTIFICATION_TOPIC_ARN",
            topic_arn
        )

        yield {
            "s3": s3,
            "table": table,
            "sqs": sqs,
            "queue_url": queue_url
        }


def create_test_image():

    with BytesIO() as buffer:

        image = Image.new(
            "RGB",
            (1500, 1000),
            color="blue"
        )

        image.save(buffer, format="JPEG")

        return buffer.getvalue()


def upload_and_create_event(
    s3,
    image_data,
    key="products/smart watch.jpg"
):

    response = s3.put_object(
        Bucket=ORIGINAL_BUCKET,
        Key=key,
        Body=image_data,
        ContentType="image/jpeg"
    )

    notification = {
        "Records": [
            {
                "eventName": "ObjectCreated:Put",
                "s3": {
                    "bucket": {
                        "name": ORIGINAL_BUCKET
                    },
                    "object": {
                        "key": quote_plus(key),
                        "size": len(image_data),
                        "sequencer": "001ABC",
                        "eTag": response["ETag"].strip('"')
                    }
                }
            }
        ]
    }

    return {
        "Records": [
            {
                "messageId": "message-001",
                "body": json.dumps(notification)
            }
        ]
    }


def receive_notifications(environment):

    sqs = environment["sqs"]

    queue_url = environment["queue_url"]

    response = sqs.receive_message(
        QueueUrl=queue_url,
        MaxNumberOfMessages=10,
        WaitTimeSeconds=0
    )

    notifications = []

    for message in response.get("Messages", []):

        envelope = json.loads(message["Body"])

        notifications.append(
            json.loads(envelope["Message"])
        )

        sqs.delete_message(
            QueueUrl=queue_url,
            ReceiptHandle=message["ReceiptHandle"]
        )

    return notifications


def test_full_processing_flow(aws_environment):

    s3 = aws_environment["s3"]

    table = aws_environment["table"]

    event = upload_and_create_event(
        s3,
        create_test_image()
    )

    response = lambda_handler(event, None)

    assert response == {
        "batchItemFailures": []
    }

    items = table.scan()["Items"]

    assert len(items) == 1

    result = items[0]

    assert result["status"] == "completed"

    assert result["notification_published"] is True

    assert result["original"]["width"] == 1500

    assert result["optimized"]["width"] == 1200

    assert result["thumbnail"]["width"] == 300

    objects = s3.list_objects_v2(
        Bucket=PROCESSED_BUCKET
    )

    assert objects["KeyCount"] == 2

    for variant, expected_size in (
        ("optimized", (1200, 800)),
        ("thumbnail", (300, 200))
    ):

        stored_image = s3.get_object(
            Bucket=PROCESSED_BUCKET,
            Key=result[variant]["s3_key"]
        )

        with Image.open(
            BytesIO(stored_image["Body"].read())
        ) as image:

            assert image.size == expected_size

    notifications = receive_notifications(
        aws_environment
    )

    assert len(notifications) == 1

    assert notifications[0]["event"] == (
        "image.processing.completed"
    )

    assert notifications[0]["image_id"] == (
        result["image_id"]
    )



def test_duplicate_processing_event(aws_environment):

    s3 = aws_environment["s3"]

    table = aws_environment["table"]

    event = upload_and_create_event(
        s3,
        create_test_image()
    )

    first_response = lambda_handler(event, None)

    assert first_response["batchItemFailures"] == []

    first_notifications = receive_notifications(
        aws_environment
    )

    assert len(first_notifications) == 1

    second_response = lambda_handler(event, None)

    assert second_response["batchItemFailures"] == []

    assert table.scan()["Count"] == 1

    objects = s3.list_objects_v2(
        Bucket=PROCESSED_BUCKET
    )

    assert objects["KeyCount"] == 2

    second_notifications = receive_notifications(
        aws_environment
    )

    assert second_notifications == []



def test_invalid_image_processing(aws_environment):

    s3 = aws_environment["s3"]

    table = aws_environment["table"]

    event = upload_and_create_event(
        s3,
        b"This is not a real image"
    )

    response = lambda_handler(event, None)

    assert response == {
        "batchItemFailures": []
    }

    items = table.scan()["Items"]

    assert len(items) == 1

    result = items[0]

    assert result["status"] == "rejected"

    assert result["error"]["code"] == (
        "INVALID_IMAGE"
    )

    assert result["notification_published"] is False

    objects = s3.list_objects_v2(
        Bucket=PROCESSED_BUCKET
    )

    assert objects["KeyCount"] == 0

    notifications = receive_notifications(
        aws_environment
    )

    assert notifications == []


def test_duplicate_rejected_event(aws_environment):

    s3 = aws_environment["s3"]

    table = aws_environment["table"]

    event = upload_and_create_event(
        s3,
        b"Invalid image"
    )

    first_response = lambda_handler(event, None)

    second_response = lambda_handler(event, None)

    assert first_response["batchItemFailures"] == []

    assert second_response["batchItemFailures"] == []

    items = table.scan()["Items"]

    assert len(items) == 1

    assert items[0]["status"] == "rejected"

    assert receive_notifications(
        aws_environment
    ) == []


def test_retry_rejected_result_persistence(
    aws_environment,
    monkeypatch
):

    s3 = aws_environment["s3"]

    table = aws_environment["table"]

    event = upload_and_create_event(
        s3,
        b"Invalid image"
    )

    original_save_result = processing_service.save_result

    error = ClientError(
        {
            "Error": {
                "Code": "InternalServerError",
                "Message": "Temporary DynamoDB failure"
            }
        },
        "PutItem"
    )

    failing_save = Mock(side_effect=error)

    monkeypatch.setattr(
        processing_service,
        "save_result",
        failing_save
    )

    first_response = lambda_handler(event, None)

    assert first_response["batchItemFailures"] == [
        {
            "itemIdentifier": "message-001"
        }
    ]

    assert table.scan()["Count"] == 0

    monkeypatch.setattr(
        processing_service,
        "save_result",
        original_save_result
    )

    second_response = lambda_handler(event, None)

    assert second_response["batchItemFailures"] == []

    items = table.scan()["Items"]

    assert len(items) == 1

    assert items[0]["status"] == "rejected"



def test_active_lock_defers_processing(aws_environment):

    s3 = aws_environment["s3"]

    table = aws_environment["table"]

    event = upload_and_create_event(
        s3,
        create_test_image()
    )

    s3_object = extract_s3_objects(
        event["Records"][0]["body"]
    )[0]

    image_id = generate_image_id(s3_object)

    owner = lock_service.acquire_lock(
        table,
        image_id
    )

    response = lambda_handler(event, None)

    assert response["batchItemFailures"] == [
        {
            "itemIdentifier": "message-001"
        }
    ]

    assert s3.list_objects_v2(
        Bucket=PROCESSED_BUCKET
    )["KeyCount"] == 0

    assert receive_notifications(
        aws_environment
    ) == []

    lock_service.release_lock(
        table,
        image_id,
        owner
    )

    retry_response = lambda_handler(event, None)

    assert retry_response["batchItemFailures"] == []

    assert table.scan()["Count"] == 1

    assert s3.list_objects_v2(
        Bucket=PROCESSED_BUCKET
    )["KeyCount"] == 2

    assert len(
        receive_notifications(aws_environment)
    ) == 1



def test_expired_lock_recovery(
    aws_environment,
    monkeypatch
):

    table = aws_environment["table"]

    image_id = "test-image"

    current_time = int(lock_service.time())

    monkeypatch.setattr(
        lock_service,
        "time",
        lambda: current_time
    )

    first_owner = lock_service.acquire_lock(
        table,
        image_id
    )

    current_time += lock_service.LEASE_SECONDS + 1

    second_owner = lock_service.acquire_lock(
        table,
        image_id
    )

    assert first_owner != second_owner

    lock_service.release_lock(
        table,
        image_id,
        first_owner
    )

    item = table.get_item(
        Key={"image_id": f"lock#{image_id}"}
    )["Item"]

    assert item["owner_token"] == second_owner

    lock_service.release_lock(
        table,
        image_id,
        second_owner
    )

    assert table.scan()["Count"] == 0



def test_lock_released_after_exception(aws_environment):

    table = aws_environment["table"]

    image_id = "test-image"

    with pytest.raises(RuntimeError):

        with lock_service.processing_lock(
            table,
            image_id
        ):

            raise RuntimeError(
                "Simulated processing failure"
            )

    response = table.get_item(
        Key={
            "image_id": f"lock#{image_id}"
        }
    )

    assert "Item" not in response
