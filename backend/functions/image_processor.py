
import json

from urllib.parse import unquote_plus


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

    objects = []

    for message in event["Records"]:

        s3_objects = extract_s3_objects(
            message["body"]
        )

        objects.extend(s3_objects)

    return {
        "status": "preview",
        "objects_received": len(objects),
        "objects": objects
    }
