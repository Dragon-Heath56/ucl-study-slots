import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

import app


class FakeTable:
    def __init__(self):
        self.items = {}

    def put_item(self, Item):
        self.items[Item["id"]] = dict(Item)

    def scan(self, Limit):
        return {"Items": list(self.items.values())[:Limit]}

    def update_item(
        self,
        Key,
        UpdateExpression,
        ConditionExpression,
        ExpressionAttributeNames,
        ExpressionAttributeValues,
        ReturnValues,
    ):
        item = self.items.get(Key["id"])
        if not item or item["claimed"] >= item["capacity"]:
            raise app.ClientError(
                {"Error": {"Code": "ConditionalCheckFailedException", "Message": "full"}},
                "UpdateItem",
            )
        item["claimed"] += ExpressionAttributeValues[":one"]
        return {"Attributes": dict(item)}

    def delete_item(self, Key):
        self.items.pop(Key["id"], None)


def api_event(method, path, body=None, path_parameters=None):
    return {
        "rawPath": path,
        "requestContext": {"http": {"method": method}},
        "pathParameters": path_parameters,
        "body": json.dumps(body) if body is not None else None,
    }


class StudySlotsTests(unittest.TestCase):
    def setUp(self):
        self.table = FakeTable()
        app._table = self.table

    def tearDown(self):
        app._table = None

    def test_create_session_stores_valid_payload(self):
        result = app.handler(
            api_event(
                "POST",
                "/sessions",
                {
                    "moduleCode": "comp0005",
                    "title": "Algorithms revision",
                    "location": "UCL Main Library",
                    "startsAt": "2026-05-01T14:00",
                    "capacity": 4,
                    "hostName": "Aisha",
                },
            ),
            None,
        )

        self.assertEqual(result["statusCode"], 201)
        body = json.loads(result["body"])
        session = body["session"]
        self.assertEqual(session["moduleCode"], "COMP0005")
        self.assertEqual(session["claimed"], 0)
        self.assertEqual(len(self.table.items), 1)

    def test_invalid_module_code_returns_400(self):
        result = app.handler(
            api_event(
                "POST",
                "/sessions",
                {
                    "moduleCode": "bad",
                    "title": "Databases",
                    "location": "Student Centre",
                    "startsAt": "2026-05-01T14:00",
                    "capacity": 3,
                    "hostName": "Sam",
                },
            ),
            None,
        )

        self.assertEqual(result["statusCode"], 400)

    def test_claim_session_increments_claimed_count(self):
        created = app.create_session(
            {
                "moduleCode": "COMP0005",
                "title": "Algorithms revision",
                "location": "UCL Main Library",
                "startsAt": "2026-05-01T14:00",
                "capacity": 1,
                "hostName": "Aisha",
            }
        )
        session_id = json.loads(created["body"])["session"]["id"]

        result = app.handler(
            api_event("PATCH", f"/sessions/{session_id}/claim", path_parameters={"id": session_id}),
            None,
        )

        self.assertEqual(result["statusCode"], 200)
        self.assertEqual(json.loads(result["body"])["session"]["claimed"], 1)

    def test_claim_full_session_returns_409(self):
        created = app.create_session(
            {
                "moduleCode": "COMP0005",
                "title": "Algorithms revision",
                "location": "UCL Main Library",
                "startsAt": "2026-05-01T14:00",
                "capacity": 1,
                "hostName": "Aisha",
            }
        )
        session_id = json.loads(created["body"])["session"]["id"]

        app.handler(api_event("PATCH", f"/sessions/{session_id}/claim"), None)
        result = app.handler(api_event("PATCH", f"/sessions/{session_id}/claim"), None)

        self.assertEqual(result["statusCode"], 409)

    def test_list_sessions_sorts_by_start_time(self):
        app.create_session(
            {
                "moduleCode": "COMP0006",
                "title": "Late session",
                "location": "Student Centre",
                "startsAt": "2026-05-02T10:00",
                "capacity": 2,
                "hostName": "Kai",
            }
        )
        app.create_session(
            {
                "moduleCode": "COMP0005",
                "title": "Early session",
                "location": "Main Library",
                "startsAt": "2026-05-01T10:00",
                "capacity": 2,
                "hostName": "Maya",
            }
        )

        result = app.handler(api_event("GET", "/sessions"), None)
        sessions = json.loads(result["body"])["sessions"]

        self.assertEqual([session["title"] for session in sessions], ["Early session", "Late session"])


if __name__ == "__main__":
    unittest.main()

