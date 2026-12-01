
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

    if result is None:

        result = process_s3_object(
            s3_client,
            s3_object,
            processed_bucket
        )

        result = save_result(table, result)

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
