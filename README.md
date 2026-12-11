

# CloudImage

## Serverless Image Processing Platform

CloudImage is an event-driven, serverless image processing platform built with Python and Amazon Web Services (AWS).

It is designed as an independent, scalable and reusable service that can be integrated with external applications and platforms.

## Project Status

Under active development.

- Local image processing: Completed.
- Infrastructure as Code: Initial implementation completed.
- Serverless processing backend: Implemented.
- Automated testing: 40 passing tests.
- Dependency version management: Completed.
- Lambda deployment package: Built for Linux.
- REST API: Pending.
- AWS deployment: Pending.

## Project Overview

CloudImage automates image validation, optimization, thumbnail generation, metadata extraction, storage and event notifications using cloud-native services.

## Implemented Features

### Image Processing

- Automatic image format detection.
- JPEG, PNG and WebP support.
- Image metadata extraction.
- Batch image processing.
- Aspect-ratio-preserving resizing.
- Format-specific image compression.
- Thumbnail generation.
- EXIF orientation correction.
- Image optimization statistics.
- Structured processing results.

### Serverless Backend

- Amazon S3 storage integration.
- Asynchronous processing with Amazon SQS.
- AWS Lambda event handling.
- DynamoDB metadata persistence.
- Amazon SNS completion notifications.
- Deterministic image identifiers.
- Partial batch failure reporting.
- Source bucket validation.

### Reliability and Concurrency

- Distributed processing locks using DynamoDB.
- Conditional writes.
- Lock ownership validation.
- Expired lock recovery.
- Automatic lock cleanup through DynamoDB TTL.
- Duplicate event handling.
- Idempotent processing.
- Temporary failure retries.
- Dead Letter Queue (DLQ).
- Permanent image rejection handling.
- Persistent rejection records.

### Image Security and Privacy

- Maximum file size of 10 MiB.
- Maximum resolution of 20 megapixels.
- Real image format validation.
- Corrupted image detection.
- Decompression bomb protection.
- Animated image rejection.
- Private EXIF metadata removal.
- Image metadata sanitization.
- PNG transparency preservation.
- Original image preservation.

## Architecture

CloudImage follows Serverless and Event-Driven Architecture (EDA).

```mermaid
flowchart TD
    A[Amazon S3 - Original Images] --> B[Amazon SQS]
    B --> C[AWS Lambda]
    B --> D[Dead Letter Queue]
    C --> E[Amazon S3 - Processed Images]
    C --> F[Amazon DynamoDB]
    C --> G[Amazon SNS]
    C --> H[Amazon CloudWatch]
    D --> H
    F --> I[Metadata and Distributed Locks]
```

## Processing Workflow

1. An image is uploaded to the original images bucket.
2. Amazon S3 sends an event notification to Amazon SQS.
3. AWS Lambda receives the processing message.
4. A deterministic image identifier is generated.
5. DynamoDB is checked for existing processing results.
6. A distributed lock is acquired when required.
7. The image is downloaded and validated.
8. Private metadata is removed and image orientation is corrected.
9. Optimized and thumbnail versions are generated.
10. Processed images are uploaded to Amazon S3.
11. Metadata and processing statistics are stored in DynamoDB.
12. A completion event is published through Amazon SNS.
13. The processing lock is released.

Invalid images are registered as rejected without unnecessary retries. Temporary technical failures are retried through SQS.

## Infrastructure as Code

The main CloudFormation template defines 15 AWS resources, including:

- Private S3 buckets.
- Server-side encryption.
- SQS processing queue.
- Dead Letter Queue.
- SQS resource access policy.
- DynamoDB metadata table with TTL.
- SNS notification topic.
- Lambda execution role and IAM policies.
- Lambda processor function.
- SQS event source mapping.
- CloudWatch log group.
- Custom CloudWatch metric filter.
- Three CloudWatch monitoring alarms.

## Project Structure

```text
cloudimage/
├── backend/
│   ├── functions/
│   │   └── image_processor.py
│   ├── services/
│   │   ├── image_service.py
│   │   ├── s3_service.py
│   │   ├── metadata_service.py
│   │   ├── notification_service.py
│   │   ├── processing_service.py
│   │   └── lock_service.py
│   └── utils/
│       └── validators.py
├── infrastructure/
│   └── template.yaml
├── scripts/
│   └── build_lambda.py
├── tests/
│   ├── test_image_processor.py
│   ├── test_image_service.py
│   ├── test_s3_service.py
│   ├── test_processing_service.py
│   └── test_serverless_integration.py
├── requirements.txt
├── requirements-dev.txt
├── requirements-lock.txt
├── main.py
├── .gitignore
└── README.md
```

## Local Development

### Prerequisites

- Python 3.13
- Git
- AWS CLI (for AWS template validation)

### Install Dependencies

```bash
python -m pip install -r requirements-dev.txt
```

Verify dependency compatibility:

```bash
python -m pip check
```

### Run Local Image Processing

Place images inside `assets/input/`.

```bash
python main.py
```

Processed images are generated in `assets/output/`.

## Automated Testing

Run the complete test suite:

```bash
python -m pytest -v
```

Current test suite: 40 passing tests.

- 32 unit tests.
- 8 integration tests.

Testing technologies:

- Pytest.
- unittest.mock.
- Moto.

Integration tests simulate AWS services locally and validate the interaction between image processing, S3, DynamoDB, SNS and SQS notification delivery.

## Infrastructure Validation

Validate the CloudFormation template locally:

```bash
cfn-lint --regions us-east-2 -- infrastructure/template.yaml
```

Validate the template through AWS:

```bash
aws cloudformation validate-template --template-body file://infrastructure/template.yaml --profile cloudimage --region us-east-2
```

## Dependency Management

Production and development dependencies are managed separately.

- `requirements.txt`: Direct production dependencies.
- `requirements-dev.txt`: Development and testing dependencies.
- `requirements-lock.txt`: Production dependency version constraints.

Pinned versions improve installation consistency and deployment reproducibility.

## Lambda Deployment Package

Build the deployment package:

```bash
python scripts/build_lambda.py
```

Generated artifact:

```text
dist/cloudimage-processor.zip
```

Target environment:

- Runtime: Python 3.13
- Operating system: Amazon Linux 2023
- Architecture: x86_64
- Package type: ZIP

Verify package integrity:

```bash
python -m zipfile -t dist/cloudimage-processor.zip
```

Development dependencies are excluded from the Lambda deployment package.

## Technology Stack

### Backend

- Python 3.13
- Boto3
- Pillow
- AWS Lambda

### Cloud Infrastructure

- Amazon S3
- Amazon SQS
- Amazon DynamoDB
- Amazon SNS
- AWS IAM
- Amazon CloudWatch
- AWS CloudFormation

### Development, Testing and DevOps

- Visual Studio Code
- AWS CLI
- Git
- GitHub
- Pytest
- Moto
- CloudFormation Linter
- Automated Lambda packaging

## Current Limitations

- Live AWS deployment and integration testing are pending.
- Native dependency execution in Amazon Linux requires validation.
- SNS consumers must handle potential duplicate notifications using event identifiers.
- Animated images are not supported in V1.
- Processed images may occasionally exceed the original file size after sanitization.
- REST API access and authentication are pending.

## Roadmap

### CloudImage V1 - Core

- [x] Project analysis and architecture.
- [x] Development environment.
- [x] Local image processing engine.
- [x] Infrastructure as Code.
- [x] Serverless processing backend.
- [x] Automated unit testing.
- [x] Simulated AWS integration testing.
- [x] Error handling and rejection management.
- [x] Distributed locks and idempotency.
- [x] Image security and privacy.
- [x] Dependency version management.
- [x] Lambda deployment packaging.
- [x] CloudWatch monitoring configuration.
- [ ] REST API with Amazon API Gateway.
- [ ] Cloud integration testing.
- [ ] Infrastructure security review.
- [ ] AWS deployment.
- [ ] Frontend interface.
- [ ] Final documentation.

### CloudImage V2 - Intelligence

- Optical Character Recognition (OCR).
- AI-powered image analysis.
- Image classification.
- Intelligent visual metadata extraction.

### CloudImage V3 - Integration

- External application integration.
- Advanced authentication and authorization.
- Reusable image processing APIs.
- Integration with the PRIORIX ecosystem.

## Project Objectives

- Develop cloud-native applications.
- Implement serverless and event-driven architectures.
- Apply Infrastructure as Code.
- Build independent and reusable services.
- Implement automated testing.
- Apply distributed systems principles.
- Apply DevOps and software engineering best practices.
- Establish a foundation for future AI-powered image processing.
