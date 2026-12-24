import json
import sys
from urllib.request import Request, urlopen

BASE_URL = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://127.0.0.1:2024"
RAW_ID = "000-12-3456"
FIRST = f"Synthetic ID {RAW_ID}. Acknowledge this message briefly."
REDACTED_FIRST = FIRST.replace(RAW_ID, "[REDACTED]")
SECOND = "Second turn, no ID. Acknowledge this message briefly."


def post(path, data):
    request = Request(
        BASE_URL + path,
        data=json.dumps(data).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urlopen(request, timeout=60) as response:
        return json.load(response)


def check(path, text, expected_human_messages):
    result = post(
        path,
        {
            "assistant_id": "agent",
            "input": {"messages": [{"role": "user", "content": text}]},
        },
    )
    messages = result["messages"]
    if [m["content"] for m in messages if m["type"] == "human"] != expected_human_messages:
        raise AssertionError("Unexpected human-message history")
    if RAW_ID in json.dumps(messages):
        raise AssertionError("The raw synthetic ID is still in the returned messages")
    if len(messages) < 2 or messages[-1]["type"] != "ai" or not messages[-1]["content"]:
        raise AssertionError("Expected a nonempty model reply")


check("/runs/wait", FIRST, [REDACTED_FIRST])
thread_id = post("/threads", {})["thread_id"]
path = f"/threads/{thread_id}/runs/wait"
check(path, FIRST, [REDACTED_FIRST])
check(path, SECOND, [REDACTED_FIRST, SECOND])
print("PASS: threadless run and two turns on a new thread")
