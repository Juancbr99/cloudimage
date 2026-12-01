
import json


def publish_completion(
    sns_client,
    topic_arn: str,
    result: dict
) -> None:

    statistics = result["statistics"]

    message = {
        "event": "image.processing.completed",
        "event_id": f'{result["image_id"]}:completed',
        "image_id": result["image_id"],
        "status": result["status"],
        "statistics": {
            "bytes_saved": int(
                statistics["bytes_saved"]
            ),
            "reduction_percentage": float(
                statistics["reduction_percentage"]
            ),
            "thumbnail_reduction_percentage": float(
                statistics["thumbnail_reduction_percentage"]
            )
        }
    }

    sns_client.publish(
        TopicArn=topic_arn,
        Message=json.dumps(message)
    )
