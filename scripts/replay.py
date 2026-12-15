import argparse
import json
import os
from pathlib import Path

import httpx


def main() -> None:
    parser = argparse.ArgumentParser(description="Replay wrapped fixture events in file order")
    parser.add_argument("fixture", type=Path)
    parser.add_argument("--base-url", default=os.getenv("BASE_URL", "http://localhost:8000"))
    parser.add_argument("--tokens-file", type=Path, default=Path("demo_tokens.json"))
    args = parser.parse_args()
    if "FEED_TOKENS_JSON" in os.environ:
        tokens = json.loads(os.environ["FEED_TOKENS_JSON"])
    else:
        tokens = json.loads(args.tokens_file.read_text(encoding="utf-8"))

    unexpected = 0
    with httpx.Client(base_url=args.base_url, timeout=15) as client:
        for number, line in enumerate(args.fixture.read_text(encoding="utf-8").splitlines(), 1):
            wrapper = json.loads(line)
            response = client.post(
                "/events",
                headers={"Authorization": f"Bearer {tokens[wrapper['feed']]}"},
                json=wrapper["event"],
            )
            expected_conflict = (
                wrapper["feed"] == "alder_feed" and wrapper["event"]["event_id"] == "evt-010"
            )
            ok = response.is_success or (expected_conflict and response.status_code == 409)
            unexpected += not ok
            print(number, wrapper["feed"], response.status_code, response.json())
    if unexpected:
        raise SystemExit(f"{unexpected} unexpected response(s)")


if __name__ == "__main__":
    main()

