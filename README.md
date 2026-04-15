# UCL Study Slots

A simple AWS serverless project for a second-year Computer Science student: a small web app where students can create and claim study meetups for UCL modules.

The project is intentionally compact, but it still uses real AWS building blocks:

- Amazon S3 for the static frontend
- Amazon API Gateway HTTP API for REST endpoints
- AWS Lambda for backend logic
- Amazon DynamoDB for persistent storage
- AWS SAM / CloudFormation for repeatable deployment

## What The App Does

Students can:

- Add a study slot with a module code, topic, location, time, capacity, and host name
- View all available study slots
- Claim a place in a session
- Delete a session after it is no longer useful

This is a good second-year project because it demonstrates HTTP APIs, serverless compute, NoSQL storage, CORS, deployment automation, and basic testing without becoming too large.

## Project Structure

```text
.
|-- backend/
|   |-- app.py
|   `-- requirements.txt
|-- frontend/
|   |-- app.js
|   |-- index.html
|   |-- styles.css
|   `-- assets/
|       `-- study-session.svg
|-- tests/
|   `-- test_app.py
|-- docs/
|   |-- architecture.md
|   `-- demo-script.md
|-- template.yaml
`-- README.md
```

## Prerequisites

Install these locally before deploying:

- AWS CLI
- AWS SAM CLI
- Python 3.12
- An AWS account with permission to create Lambda, API Gateway, DynamoDB, S3, IAM, and CloudFormation resources

Check your AWS identity:

```powershell
aws sts get-caller-identity
```

## Run The Backend Tests

The tests use only the Python standard library.

```powershell
python -m unittest discover -s tests
```

## Deploy The Backend And S3 Bucket

From the project root:

```powershell
sam build
sam deploy --guided
```

Suggested answers for `sam deploy --guided`:

- Stack Name: `ucl-study-slots`
- AWS Region: your closest region, for example `eu-west-2`
- Confirm changes before deploy: `Y`
- Allow SAM CLI IAM role creation: `Y`
- Save arguments to configuration file: `Y`

After deployment, SAM prints outputs including:

- `ApiEndpoint`
- `FrontendBucketName`
- `StaticSiteUrl`

## Upload The Frontend

Set the stack name, fetch the S3 bucket name, then upload the files:

```powershell
$stack = "ucl-study-slots"
$bucket = aws cloudformation describe-stacks --stack-name $stack --query "Stacks[0].Outputs[?OutputKey=='FrontendBucketName'].OutputValue" --output text
aws s3 sync .\frontend "s3://$bucket" --delete
```

Open the `StaticSiteUrl` output in your browser.

On the page, paste the `ApiEndpoint` value into the API endpoint field and press save.

## API Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/sessions` | List study slots |
| `POST` | `/sessions` | Create a study slot |
| `PATCH` | `/sessions/{id}/claim` | Claim one seat |
| `DELETE` | `/sessions/{id}` | Delete a study slot |

Example create request:

```json
{
  "moduleCode": "COMP0005",
  "title": "Algorithms revision",
  "location": "UCL Main Library",
  "startsAt": "2026-05-01T14:00",
  "capacity": 4,
  "hostName": "Aisha"
}
```

## Clean Up

Delete the deployed stack when you are finished:

```powershell
sam delete --stack-name ucl-study-slots
```

This helps avoid leaving cloud resources behind.

## Ideas For Extension

- Add Amazon Cognito login for UCL students
- Add a DynamoDB global secondary index by module code
- Add validation that prevents sessions in the past
- Add CloudWatch dashboard metrics
- Add SNS email notifications when a seat is claimed

