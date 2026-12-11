
from time import time
from uuid import uuid4
from contextlib import contextmanager
from botocore.exceptions import ClientError


LEASE_SECONDS = 120

LOCK_TTL_SECONDS = 86400


class ProcessingInProgressError(RuntimeError):
    pass


def acquire_lock(table, image_id: str) -> str:

    owner_token = uuid4().hex

    now = int(time())

    try:

        table.put_item(
            Item={
                "image_id": f"lock#{image_id}",
                "owner_token": owner_token,
                "lease_until": now + LEASE_SECONDS,
                "expires_at": now + LOCK_TTL_SECONDS
            },
            ConditionExpression=(
                "attribute_not_exists(image_id) "
                "OR lease_until <= :now"
            ),
            ExpressionAttributeValues={
                ":now": now
            }
        )

    except ClientError as error:

        if error.response["Error"]["Code"] == (
            "ConditionalCheckFailedException"
        ):

            raise ProcessingInProgressError(
                "Image processing is already in progress"
            ) from error

        raise

    return owner_token


def release_lock(
    table,
    image_id: str,
    owner_token: str
) -> None:

    try:

        table.delete_item(
            Key={
                "image_id": f"lock#{image_id}"
            },
            ConditionExpression=(
                "owner_token = :owner"
            ),
            ExpressionAttributeValues={
                ":owner": owner_token
            }
        )

    except ClientError as error:

        if error.response["Error"]["Code"] != (
            "ConditionalCheckFailedException"
        ):

            raise


@contextmanager
def processing_lock(table, image_id: str):

    owner_token = acquire_lock(table, image_id)

    try:

        yield

    finally:

        release_lock(
            table,
            image_id,
            owner_token
        )

