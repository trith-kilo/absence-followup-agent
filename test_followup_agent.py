from followup_agent import SAMPLE, build_queue, decide, metrics
from pathlib import Path
import tempfile

def test_priority_order_and_drafts():
    q = build_queue(SAMPLE)
    assert [x["priority"] for x in q] == ["high", "medium", "normal"]
    assert all(x["status"] == "pending_approval" for x in q)
    assert all("未到班" in x["draft"] for x in q)

def test_human_approval_and_record():
    q = build_queue(SAMPLE)
    with tempfile.TemporaryDirectory() as d:
        rec = Path(d) / "records.jsonl"
        item = decide(q, q[0]["id"], "approved", rec)
        assert item["status"] == "approved"
        assert rec.read_text(encoding="utf-8").count("\n") == 1
        try:
            decide(q, q[0]["id"], "rejected", rec)
            raise AssertionError("double decision must fail")
        except ValueError:
            pass
    assert metrics(q)["decided"] == 1

if __name__ == "__main__":
    test_priority_order_and_drafts()
    test_human_approval_and_record()
    print("PASS: 2 tests")
