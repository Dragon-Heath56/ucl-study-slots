import base64
import json
import os
import re
from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

try:
    import boto3
    from botocore.exceptions import ClientError
except ImportError:  # Allows the unit tests to run without AWS packages installed.
    boto3 = None

    class ClientError(Exception):
        def __init__(self, response, operation_name):
            super().__init__(response.get("Error", {}).get("Message", operation_name))
            self.response = response
            self.operation_name = operation_name


CORS_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Headers": "Content-Type",
    "Access-Control-Allow-Methods": "GET,POST,PATCH,DELETE,OPTIONS",
    "Content-Type": "application/json",
}

MODULE_RE = re.compile(r"^[A-Z]{3,5}\d{4}$")
MAX_CAPACITY = 12

_table = None


def handler(event, context):
    method = _method_from(event)
    path = _path_from(event)

    if method == "OPTIONS":
        return response(204)

    try:
        if method == "GET" and path == "/sessions":
            return list_sessions()
        if method == "POST" and path == "/sessions":
            return create_session(parse_json_body(event))
        if method == "PATCH" and path.endswith("/claim"):
            return claim_session(_path_id(event))
        if method == "DELETE":
            return delete_session(_path_id(event))
        return response(404, {"message": "Route not found"})
    except ValueError as error:
        return response(400, {"message": str(error)})
    except ClientError as error:
        code = error.response.get("Error", {}).get("Code")
        if code == "ConditionalCheckFailedException":
            return response(409, {"message": "This study slot is already full or no longer exists"})
        raise


def list_sessions():
    result = table().scan(Limit=50)
    sessions = [to_plain_json(item) for item in result.get("Items", [])]
    sessions.sort(key=lambda item: item.get("startsAt", ""))
    return response(200, {"sessions": sessions})


def create_session(payload):
    session = normalise_session(payload)
    table().put_item(Item=session)
    return response(201, {"session": to_plain_json(session)})


def claim_session(session_id):
    if not session_id:
        raise ValueError("Missing study slot id")

    result = table().update_item(
        Key={"id": session_id},
        UpdateExpression="SET #claimed = #claimed + :one",
        ConditionExpression="attribute_exists(id) AND #claimed < #capacity",
        ExpressionAttributeNames={"#claimed": "claimed", "#capacity": "capacity"},
        ExpressionAttributeValues={":one": 1},
        ReturnValues="ALL_NEW",
    )
    return response(200, {"session": to_plain_json(result["Attributes"])})


def delete_session(session_id):
    if not session_id:
        raise ValueError("Missing study slot id")

    table().delete_item(Key={"id": session_id})
    return response(204)


def normalise_session(payload):
    module_code = required_text(payload, "moduleCode").upper()
    title = required_text(payload, "title")
    location = required_text(payload, "location")
    starts_at = required_text(payload, "startsAt")
    host_name = required_text(payload, "hostName")

    if not MODULE_RE.match(module_code):
        raise ValueError("Module code should look like COMP0005")
    if len(title) > 80:
        raise ValueError("Title must be 80 characters or fewer")
    if len(location) > 80:
        raise ValueError("Location must be 80 characters or fewer")
    if len(host_name) > 40:
        raise ValueError("Host name must be 40 characters or fewer")

    try:
        capacity = int(payload.get("capacity", 0))
    except (TypeError, ValueError):
        raise ValueError("Capacity must be a number")

    if capacity < 1 or capacity > MAX_CAPACITY:
        raise ValueError(f"Capacity must be between 1 and {MAX_CAPACITY}")

    validate_datetime(starts_at)

    return {
        "id": str(uuid4()),
        "moduleCode": module_code,
        "title": title,
        "location": location,
        "startsAt": starts_at,
        "capacity": capacity,
        "claimed": 0,
        "hostName": host_name,
        "createdAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def required_text(payload, key):
    value = payload.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} is required")
    return value.strip()


def validate_datetime(value):
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError("startsAt must be an ISO date/time")


def parse_json_body(event):
    raw_body = event.get("body") or "{}"
    if event.get("isBase64Encoded"):
        raw_body = base64.b64decode(raw_body).decode("utf-8")
    try:
        data = json.loads(raw_body)
    except json.JSONDecodeError:
        raise ValueError("Request body must be valid JSON")
    if not isinstance(data, dict):
        raise ValueError("Request body must be a JSON object")
    return data


def response(status_code, body=None):
    if status_code == 204:
        return {"statusCode": status_code, "headers": CORS_HEADERS, "body": ""}
    return {
        "statusCode": status_code,
        "headers": CORS_HEADERS,
        "body": json.dumps(body or {}),
    }


def table():
    global _table
    if _table is None:
        if boto3 is None:
            raise RuntimeError("boto3 is required when running against AWS")
        table_name = os.environ["TABLE_NAME"]
        _table = boto3.resource("dynamodb").Table(table_name)
    return _table


def _method_from(event):
    return (
        event.get("requestContext", {})
        .get("http", {})
        .get("method", event.get("httpMethod", ""))
        .upper()
    )


def _path_from(event):
    return event.get("rawPath") or event.get("path") or ""


def _path_id(event):
    params = event.get("pathParameters") or {}
    if params.get("id"):
        return params["id"]

    parts = [part for part in _path_from(event).split("/") if part]
    if len(parts) >= 2 and parts[0] == "sessions":
        return parts[1]
    return ""


def to_plain_json(value):
    if isinstance(value, list):
        return [to_plain_json(item) for item in value]
    if isinstance(value, dict):
        return {key: to_plain_json(item) for key, item in value.items()}
    if isinstance(value, Decimal):
        return int(value) if value % 1 == 0 else float(value)
    return value

