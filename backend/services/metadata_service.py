
import json

from decimal import Decimal
from datetime import datetime, timezone
from botocore.exceptions import ClientError


def get_result(table, image_id: str) -> dict | None:

    response = table.get_item(
        Key={"image_id": image_id},
        ConsistentRead=True
    )

    return response.get("Item")


def save_result(table, result: dict) -> dict:

    item = json.loads(
        json.dumps(result),
        parse_float=Decimal
    )

    timestamp = datetime.now(timezone.utc).isoformat()

    item["created_at"] = timestamp
    item["updated_at"] = timestamp
    item["notification_published"] = False

    try:

        table.put_item(
            Item=item,
            ConditionExpression="attribute_not_exists(image_id)"
        )

    except ClientError as error:

        if error.response["Error"]["Code"] != (
            "ConditionalCheckFailedException"
        ):
            raise

        existing = get_result(table, item["image_id"])

        if existing is None:
            raise

        return existing

    return item


def mark_notification_published(
    table,
    image_id: str
) -> None:

    table.update_item(
        Key={"image_id": image_id},
        UpdateExpression=(
            "SET notification_published = :published, "
            "updated_at = :timestamp"
        ),
        ConditionExpression="attribute_exists(image_id)",
        ExpressionAttributeValues={
            ":published": True,
            ":timestamp": datetime.now(
                timezone.utc
            ).isoformat()
        }
    )
