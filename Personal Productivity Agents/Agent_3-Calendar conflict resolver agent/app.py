import csv
import json
import requests
from datetime import datetime, timedelta
from dataclasses import dataclass
from typing import List

# ================== CONFIG ==================
OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "mistral:latest"
BUFFER_MINUTES = 10
PRIORITY_MAP = {"low": 1, "medium": 2, "high": 3}

# ============================================

@dataclass
class Event:
    title: str
    start: datetime
    end: datetime
    priority: int
    event_type: str
    flexible: bool


def parse_datetime(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%d %H:%M")


def read_calendar(path="calendar.csv") -> List[Event]:
    events = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            events.append(Event(
                title=row["title"],
                start=parse_datetime(row["start_time"]),
                end=parse_datetime(row["end_time"]),
                priority=PRIORITY_MAP[row["priority"].lower()],
                event_type=row["type"],
                flexible=row["flexible"].lower() == "yes"
            ))
    return sorted(events, key=lambda e: e.start)


# ================== LLM ==================

def ollama_suggest(a: Event, b: Event, conflict_type: str) -> str:
    prompt = f"""
You are a scheduling assistant.

Conflict type: {conflict_type}

Event A:
- Title: {a.title}
- Start: {a.start}
- End: {a.end}
- Priority: {a.priority}
- Flexible: {a.flexible}

Event B:
- Title: {b.title}
- Start: {b.start}
- End: {b.end}
- Priority: {b.priority}
- Flexible: {b.flexible}

Give ONE short actionable suggestion.
No explanation.
"""

    payload = {
        "model": MODEL_NAME,
        "prompt": prompt,
        "stream": False
    }

    r = requests.post(OLLAMA_URL, json=payload)
    if r.status_code != 200:
        raise RuntimeError("Ollama failure")

    return r.json()["response"].strip()


# ================== FALLBACK ==================

def fallback_resolution(a: Event, b: Event) -> str:
    if a.priority > b.priority and b.flexible:
        return f"Reschedule '{b.title}'"
    if b.priority > a.priority and a.flexible:
        return f"Reschedule '{a.title}'"
    if a.flexible and b.flexible:
        return "Shorten or reschedule one event"
    return "Requires human decision"


# ================== CONFLICT DETECTION ==================

def detect_conflicts(events: List[Event]):
    conflicts = []

    for i in range(len(events) - 1):
        a = events[i]
        b = events[i + 1]

        overlap = a.end > b.start
        no_buffer = (b.start - a.end) < timedelta(minutes=BUFFER_MINUTES)

        if overlap or no_buffer:
            conflict_type = "overlap" if overlap else "no_buffer"
            severity = "high" if a.priority == 3 or b.priority == 3 else "medium"

            try:
                suggestion = ollama_suggest(a, b, conflict_type)
            except Exception:
                suggestion = fallback_resolution(a, b)

            conflicts.append({
                "event_a": a.title,
                "event_b": b.title,
                "type": conflict_type,
                "severity": severity,
                "suggestion": suggestion
            })

    return conflicts


# ================== MAIN ==================

def main():
    events = read_calendar()
    conflicts = detect_conflicts(events)

    with open("conflicts.json", "w", encoding="utf-8") as f:
        json.dump(conflicts, f, indent=2, ensure_ascii=False)

    with open("conflicts.txt", "w", encoding="utf-8") as f:
        f.write("Calendar Conflict Report\n")
        f.write("=" * 40 + "\n\n")
        for c in conflicts:
            f.write(f"- Conflict between {c['event_a']} and {c['event_b']}\n")
            f.write(f"  Type: {c['type']}, Severity: {c['severity']}\n")
            f.write(f"  Suggested Action: {c['suggestion']}\n\n")

    print("✅ Conflict analysis complete.")
    print(f"Detected {len(conflicts)} conflicts.")


if __name__ == "__main__":
    main()
