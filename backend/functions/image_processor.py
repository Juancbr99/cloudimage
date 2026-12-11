
import json
import os
import logging
import boto3

from urllib.parse import unquote_plus

from backend.services.processing_service import (
    process_event_object
)

from backend.services.lock_service import (
    ProcessingInProgressError
)

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


def extract_s3_objects(message_body: str) -> list[dict]:

    notification = json.loads(message_body)

    objects = []

    if notification.get("Event") == "s3:TestEvent":
        return objects

    for record in notification["Records"]:

        if not record["eventName"].startswith("ObjectCreated:"):
            continue

        bucket = record["s3"]["bucket"]["name"]

        object_data = record["s3"]["object"]

        key = unquote_plus(object_data["key"])

        objects.append({
            "bucket": bucket,
            "key": key,
            "size_bytes": object_data["size"],
            "sequencer": object_data["sequencer"],
            "etag": object_data["eTag"]
        })

    return objects



def lambda_handler(event, context):

    original_bucket = os.environ["ORIGINAL_BUCKET"]

    processed_bucket = os.environ["PROCESSED_BUCKET"]

    table_name = os.environ["METADATA_TABLE"]

    topic_arn = os.environ["NOTIFICATION_TOPIC_ARN"]

    s3_client = boto3.client("s3")

    sns_client = boto3.client("sns")

    dynamodb = boto3.resource("dynamodb")

    table = dynamodb.Table(table_name)

    return handle_sqs_event(
        event,
        s3_client=s3_client,
        table=table,
        sns_client=sns_client,
        original_bucket=original_bucket,
        processed_bucket=processed_bucket,
        topic_arn=topic_arn
    )




def handle_sqs_event(
    event: dict,
    *,
    s3_client,
    table,
    sns_client,
    original_bucket: str,
    processed_bucket: str,
    topic_arn: str
) -> dict:

    failures = []

    for message in event["Records"]:

        message_id = message["messageId"]

        try:

            objects = extract_s3_objects(
                message["body"]
            )

            for s3_object in objects:

                if s3_object["bucket"] != original_bucket:
                    raise ValueError(
                        "Unexpected source bucket"
                    )

                result = process_event_object(
                    s3_client,
                    table,
                    sns_client,
                    s3_object,
                    processed_bucket,
                    topic_arn
                )

                
                if result.get("status") == "rejected":

                    logger.warning(
                        "Image rejected: %s",
                        result["image_id"]
                    )

                else:

                    logger.info(
                        "Image processed: %s",
                        result["image_id"]
                    )


        except ProcessingInProgressError:

            logger.warning(
                "Processing deferred: %s",
                message_id
            )

            failures.append({
                "itemIdentifier": message_id
            })


        except Exception as error:

            logger.error(
                "Message failed: %s | Error type: %s",
                message_id,
                type(error).__name__
            )

            failures.append({
                "itemIdentifier": message_id
            })

    return {
        "batchItemFailures": failures
    }
