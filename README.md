
# CloudImage

## Serverless Image Processing Platform

CloudImage is an event-driven, serverless image processing platform built with Python and Amazon Web Services (AWS).

It is designed as an independent and reusable service that can be integrated with external applications and platforms.

## Project Status

Under active development.

- Local image processing: Completed.
- Automated testing: 25 passing tests.
- Infrastructure as Code: Initial implementation completed.
- Lambda deployment package: Built for Linux.
- AWS deployment: Pending.
- REST API: Pending.

## Project Overview

CloudImage automates image validation, optimization, thumbnail generation, metadata extraction, storage, and event notifications using cloud-native services.

## Implemented Features

### Image Processing

- Automatic image format detection.
- JPEG, PNG and WebP support.
- Image metadata extraction.
- Batch image processing.
- File size and resolution validation.
- Aspect-ratio-preserving resizing.
- Format-specific image compression.
- Thumbnail generation.
- EXIF orientation correction.
- Image optimization statistics.
- Structured processing results.

### Serverless Backend

- Amazon S3 image storage integration.
- Asynchronous processing with Amazon SQS.
- AWS Lambda event handling.
- DynamoDB metadata persistence.
- Amazon SNS completion notifications.
- Deterministic image identifiers.
- Basic idempotency and retry handling.
- Partial batch failure reporting.
- Source bucket validation.

### Infrastructure as Code

AWS infrastructure is defined using CloudFormation:

- Private S3 buckets.
- Server-side encryption.
- SQS processing queue.
- Dead Letter Queue (DLQ).
- SQS resource access policy.
- DynamoDB metadata table.
- SNS notification topic.
- Lambda execution role and IAM policies.
- Lambda processor function.
- SQS event source mapping.
- CloudWatch log group.
- Custom CloudWatch metric filter.
- CloudWatch monitoring alarms.

The main infrastructure template defines 15 AWS resources.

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
```

## Processing Workflow

1. An image is uploaded to the original images bucket.
2. Amazon S3 sends an event notification to Amazon SQS.
3. AWS Lambda receives the processing message.
4. The image is downloaded and validated.
5. Optimized and thumbnail versions are generated.
6. Processed images are uploaded to Amazon S3.
7. Metadata and statistics are stored in DynamoDB.
8. A completion event is published through Amazon SNS.
9. Execution logs and failures are monitored through CloudWatch.

This workflow is implemented in code and infrastructure configuration but has not yet been validated through a live AWS deployment.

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
│   │   └── processing_service.py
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
│   └── test_processing_service.py
├── requirements.txt
├── requirements-dev.txt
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

### Run Local Image Processing

Place images inside `assets/input/`.

```bash
python main.py
```

Processed images are generated in `assets/output/`.

### Run Automated Tests

```bash
python -m pytest -v
```

Current test suite: 25 passing tests.

AWS services are mocked during local unit testing.

## Infrastructure Validation

Validate the CloudFormation template locally:

```bash
cfn-lint --regions us-east-2 -- infrastructure/template.yaml
```

Validate the template through AWS using a configured CLI profile:

```bash
aws cloudformation validate-template --template-body file://infrastructure/template.yaml --profile cloudimage --region us-east-2
```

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

### Development and DevOps

- Visual Studio Code
- AWS CLI
- Git
- GitHub
- Pytest
- CloudFormation Linter
- Automated Lambda packaging

## Security and Reliability

- Private S3 storage.
- Encryption at rest.
- Restricted IAM execution permissions.
- Environment-based configuration.
- Input validation.
- Deterministic processing identifiers.
- Conditional DynamoDB writes.
- Asynchronous retries.
- Dead Letter Queue.
- CloudWatch logging and monitoring.

Additional security hardening and cloud integration testing are planned before production use.

## Roadmap

### CloudImage V1 - Core

- [x] Project analysis and architecture.
- [x] Development environment.
- [x] Local image processing engine.
- [x] Automated unit testing.
- [x] Initial Infrastructure as Code.
- [x] Serverless processing implementation.
- [x] Lambda deployment packaging.
- [x] CloudWatch monitoring configuration.
- [ ] REST API with Amazon API Gateway.
- [ ] Cloud integration testing.
- [ ] Security hardening.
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
- Authentication and authorization.
- Reusable image processing APIs.
- Integration with the PRIORIX ecosystem.

## Project Objectives

- Develop cloud-native applications.
- Implement serverless architectures.
- Apply Infrastructure as Code.
- Build reusable and scalable services.
- Implement automated testing.
- Apply DevOps and software engineering best practices.
- Establish a foundation for future AI-powered image processing.
