# Demo Script

Use this as a short presentation script.

## 1. Problem

Students often organise revision sessions through group chats, where useful details disappear quickly. This app gives a simple shared board for small study slots.

## 2. Architecture

The frontend is hosted as static files in Amazon S3. It calls an API Gateway HTTP API. API Gateway invokes a Python Lambda function. The Lambda function stores sessions in DynamoDB.

## 3. Live Demo

1. Open the S3 static website URL.
2. Paste the API Gateway endpoint and save it.
3. Create a session for `COMP0005`.
4. Refresh the list.
5. Claim a seat.
6. Delete the session.

## 4. Code Walkthrough

Show these files:

- `template.yaml`: defines all AWS resources
- `backend/app.py`: contains request routing, validation, DynamoDB writes, and JSON responses
- `tests/test_app.py`: tests the Lambda logic without needing AWS
- `frontend/app.js`: calls the deployed API from the browser

## 5. What I Learned

- How HTTP requests reach Lambda through API Gateway
- How DynamoDB stores JSON-like items
- How CORS affects browser calls to APIs
- How SAM packages and deploys cloud infrastructure
- How to separate frontend, backend, and infrastructure code

## 6. Possible Improvements

- Add UCL login with Cognito
- Filter sessions by module
- Add automatic expiry for old sessions with DynamoDB TTL
- Use CloudFront instead of direct S3 website hosting

