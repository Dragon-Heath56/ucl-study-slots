# Architecture

## Overview

UCL Study Slots is a serverless CRUD app. The frontend is static HTML, CSS, and JavaScript. The backend is a single Lambda function exposed through API Gateway. DynamoDB stores each study slot as one item.

```mermaid
flowchart LR
    Browser[Student Browser] --> S3[S3 Static Website]
    Browser --> API[API Gateway HTTP API]
    API --> Lambda[AWS Lambda Python Handler]
    Lambda --> DynamoDB[DynamoDB StudySlotsTable]
    Lambda --> CloudWatch[CloudWatch Logs]
```

## Request Flow

1. A student opens the static site from S3.
2. The browser calls API Gateway using `fetch`.
3. API Gateway invokes the Python Lambda function.
4. Lambda validates the request and reads or writes DynamoDB.
5. Lambda returns JSON to the browser.

## Data Model

Each DynamoDB item uses `id` as the partition key.

| Attribute | Type | Example |
| --- | --- | --- |
| `id` | string | `b3f3...` |
| `moduleCode` | string | `COMP0005` |
| `title` | string | `Algorithms revision` |
| `location` | string | `UCL Main Library` |
| `startsAt` | string | `2026-05-01T14:00` |
| `capacity` | number | `4` |
| `claimed` | number | `1` |
| `hostName` | string | `Aisha` |
| `createdAt` | string | `2026-04-15T09:30:00+00:00` |

## Why These Services

S3 is useful because the frontend has no server-side rendering and can be served as static files.

API Gateway is useful because it turns HTTPS requests into Lambda invocations and handles CORS.

Lambda is useful because the backend code runs only when a request arrives.

DynamoDB is useful because the app needs a small, low-maintenance database with simple key-value access.

CloudFormation through SAM is useful because the infrastructure can be created, updated, and deleted reliably.

## Security Notes

This version is intentionally simple for coursework. It uses a public S3 website and an open API so the demo is easy to run.

For a production version, add:

- Amazon Cognito authentication
- API Gateway authorizers
- Stricter CORS origins
- A private S3 bucket with CloudFront
- Input rate limiting or AWS WAF

## Cost Notes

The project should fit inside very low usage levels if only used for a coursework demo. Still, delete the stack after the demo with:

```powershell
sam delete --stack-name ucl-study-slots
```

