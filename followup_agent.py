#!/usr/bin/env python3
"""缺課 Follow-up Agent — prototype (fictional sample data only).

Flow: Trigger -> Data -> Reasoning -> Action(draft) -> Human Approval -> Record
No message is ever sent by this program. It only prepares drafts for a
human to approve, and writes an audit record of every decision.
"""
import argparse, csv, json, sys
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path

@dataclass
class Absence:
    student: str
    branch: str
    class_name: str
    date: str
    prior_absences_30d: int
    guardian_contact_masked: str  # masked on purpose: real contact stays in the source system

def classify(a: Absence) -> tuple[str, str]:
    """Return (priority, reasoning). Deterministic rules, no LLM guessing."""
    n = a.prior_absences_30d + 1
    if n >= 3:
        return "high", f"30 天內第 {n} 次缺課，建議行政親自關懷並確認是否有長期因素"
    if n == 2:
        return "medium", "30 天內第 2 次缺課，建議當日聯絡並記錄原因"
    return "normal", "首次缺課，當日例行聯絡即可"

def draft_message(a: Absence, priority: str) -> str:
    care = "我們有點擔心，想了解一下狀況，" if priority == "high" else ""
    return (f"您好，這裡是{a.branch}。{a.student}今天（{a.date}）{a.class_name}未到班，"
            f"{care}請問是身體不適還是有其他安排？方便時回覆我們即可，"
            f"我們會協助安排補課。謝謝您。")

def build_queue(absences: list[Absence]) -> list[dict]:
    queue = []
    for i, a in enumerate(absences, 1):
        priority, reasoning = classify(a)
        queue.append({
            "id": f"FU-{i:03d}", "status": "pending_approval",
            "priority": priority, "reasoning": reasoning,
            "student": a.student, "branch": a.branch, "class": a.class_name,
            "date": a.date, "guardian_contact_masked": a.guardian_contact_masked,
            "draft": draft_message(a, priority),
        })
    order = {"high": 0, "medium": 1, "normal": 2}
    return sorted(queue, key=lambda x: order[x["priority"]])

def decide(queue: list[dict], item_id: str, decision: str, record_path: Path) -> dict:
    if decision not in ("approved", "rejected"):
        raise ValueError("decision must be approved or rejected")
    for item in queue:
        if item["id"] == item_id:
            if item["status"] != "pending_approval":
                raise ValueError(f"{item_id} already decided: {item['status']}")
            item["status"] = decision
            record = {"id": item_id, "decision": decision,
                      "at": datetime.now().isoformat(timespec="seconds"),
                      "note": "approved = ready for staff to send via official channel; this prototype never sends"}
            with record_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
            return item
    raise KeyError(item_id)

def metrics(queue: list[dict]) -> dict:
    total = len(queue)
    decided = sum(1 for q in queue if q["status"] != "pending_approval")
    return {"total_absences": total, "decided": decided,
            "pending": total - decided,
            "high_priority": sum(1 for q in queue if q["priority"] == "high"),
            "decision_rate": round(decided / total, 2) if total else 0}

SAMPLE = [
    Absence("小明（範例）", "範例分校", "國一數學 A 班", "2026-12-17", 0, "09**-***-101"),
    Absence("小華（範例）", "範例分校", "國二英文 B 班", "2026-12-17", 1, "09**-***-202"),
    Absence("小美（範例）", "範例分校", "國三理化 C 班", "2026-12-17", 3, "09**-***-303"),
]

def load_csv(path: str) -> list[Absence]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        return [Absence(r["student"], r["branch"], r["class_name"], r["date"],
                        int(r["prior_absences_30d"]), r["guardian_contact_masked"])
                for r in csv.DictReader(f)]

def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--csv", help="absence CSV; omit to run fictional sample")
    p.add_argument("--approve", metavar="ID", help="approve one queued draft (does not send)")
    p.add_argument("--reject", metavar="ID", help="reject one queued draft")
    args = p.parse_args()
    queue = build_queue(load_csv(args.csv) if args.csv else SAMPLE)
    here = Path(__file__).parent
    if args.approve or args.reject:
        item = decide(queue, args.approve or args.reject,
                      "approved" if args.approve else "rejected", here / "records.jsonl")
        print(json.dumps(item, ensure_ascii=False, indent=2))
    else:
        print(json.dumps({"queue": queue, "metrics": metrics(queue)},
                         ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    sys.exit(main())
