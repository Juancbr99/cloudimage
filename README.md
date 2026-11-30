
# CloudImage

## Serverless Image Processing Platform

CloudImage is an event-driven, serverless image processing platform built with Python and Amazon Web Services (AWS).

## Project Status

Under development.

## Project Overview

CloudImage aims to automate image storage, processing, metadata extraction, and notifications using cloud-native services.


## Implemented Features

- Automatic image format detection.
- Image metadata extraction.
- Batch image processing.
- Image validation and error handling.
- Aspect-ratio-preserving resizing.
- Format-specific image compression.
- Thumbnail generation.
- EXIF orientation correction.
- Image optimization statistics.
- Structured JSON processing results.
- Automated testing with Pytest.

## Planned Features

- Amazon S3 storage integration.
- AWS Lambda processing.
- DynamoDB metadata persistence.
- Asynchronous processing with Amazon SQS.
- Notifications with Amazon SNS.
- REST API integration.
- Cloud monitoring and logging.

## Local Development

Install development dependencies:

```bash
python -m pip install -r requirements-dev.txt
```

Place product images inside `assets/input/`.

Run the image processor:

```bash
python main.py
```

Processed images are generated in `assets/output/`.

Run automated tests:

```bash
python -m pytest -v
```


## Technology Stack

### Backend

- Python 3.13
- Boto3
- Pillow
- AWS Lambda

### Cloud Infrastructure

- Amazon S3
- Amazon DynamoDB (proposed)
- Amazon API Gateway
- Amazon SQS
- Amazon SNS
- AWS IAM
- Amazon CloudWatch
- AWS CloudFormation

### Development Tools

- Visual Studio Code
- AWS CLI
- Git
- GitHub
- Pytest

## Architecture

Serverless and Event-Driven Architecture (EDA).

## Project Objectives

- Develop cloud-native applications.
- Implement serverless architectures.
- Apply Infrastructure as Code (IaC).
- Implement secure and scalable AWS solutions.
- Follow software engineering best practices.
