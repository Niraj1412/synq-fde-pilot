from tests.conftest import auth
from tests.test_events import upsert


async def test_visibility_and_no_fallback(post_event, client):
    await post_event("alder-feed-token", **upsert("public-1", 1, days=30))
    private = upsert("private-2", 2, days=45)
    private["visibility"] = "finance"
    await post_event("alder-feed-token", **private)

    payload = {"supplier": "Kite Bearings", "question": "What are the payment terms?"}
    operations = await client.post("/answers", headers=auth("alder-ops-token"), json=payload)
    finance = await client.post("/answers", headers=auth("alder-fin-token"), json=payload)
    assert operations.json() == {"status": "insufficient_evidence", "citations": []}
    assert finance.json()["net_days"] == 45


async def test_conflicting_documents_return_all_exact_lines(post_event, client):
    await post_event("alder-feed-token", **upsert("one", 1, days=30, document_id="one"))
    await post_event("alder-feed-token", **upsert("two", 1, days=60, document_id="two"))
    response = await client.post(
        "/answers",
        headers=auth("alder-ops-token"),
        json={"supplier": "Kite Bearings", "question": "What are the payment terms?"},
    )
    body = response.json()
    assert body["status"] == "conflicting_evidence"
    assert "net_days" not in body
    assert {item["line"] for item in body["citations"]} == {
        "Payment terms: net 30 days.",
        "Payment terms: net 60 days.",
    }


async def test_malformed_input_is_atomic(post_event):
    bad = upsert("bad", 1)
    del bad["excerpt"]
    response = await post_event("alder-feed-token", **bad)
    assert response.status_code == 422

    corrected = upsert("bad", 1)
    response = await post_event("alder-feed-token", **corrected)
    assert response.json() == {"status": "applied"}

    explicit_nulls = {
        "event_id": "withdraw-null",
        "document_id": "other",
        "revision": 1,
        "operation": "withdraw",
        "supplier": None,
    }
    response = await post_event("alder-feed-token", **explicit_nulls)
    assert response.status_code == 422

