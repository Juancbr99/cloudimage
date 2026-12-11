
from backend.services.lock_service import processing_lock

from backend.services.s3_service import (
    generate_image_id,
    process_s3_object
)

from backend.services.metadata_service import (
    get_result,
    save_result,
    mark_notification_published
)

from backend.services.notification_service import (
    publish_completion
)

from backend.utils.validators import ImageValidationError


def create_rejected_result(
    s3_object: dict,
    error: ImageValidationError
) -> dict:

    return {
        "image_id": generate_image_id(s3_object),

        "status": "rejected",

        "original": {
            "bucket": s3_object["bucket"],
            "s3_key": s3_object["key"],
            "size_bytes": s3_object["size_bytes"]
        },

        "error": {
            "code": "INVALID_IMAGE",
            "message": str(error)
        }
    }



def process_event_object(
    s3_client,
    table,
    sns_client,
    s3_object: dict,
    processed_bucket: str,
    topic_arn: str
) -> dict:

    image_id = generate_image_id(s3_object)

    result = get_result(table, image_id)

    if result is not None:

        if (
            result["status"] == "rejected"
            or result["notification_published"]
        ):

            return result

    with processing_lock(table, image_id):

        result = get_result(table, image_id)

        if result is None:

            try:

                result = process_s3_object(
                    s3_client,
                    s3_object,
                    processed_bucket
                )

            except ImageValidationError as error:

                result = create_rejected_result(
                    s3_object,
                    error
                )

            result = save_result(table, result)

        if result["status"] == "rejected":

            return result

        if not result["notification_published"]:

            publish_completion(
                sns_client,
                topic_arn,
                result
            )

            mark_notification_published(
                table,
                image_id
            )

            result["notification_published"] = True

        return result
