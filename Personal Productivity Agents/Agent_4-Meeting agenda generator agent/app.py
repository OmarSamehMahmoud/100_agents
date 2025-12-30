import json
import requests
from datetime import date

# ================== CONFIG ==================
OLLAMA_URL = "http://10.11.3.181:11434/api/generate"
MODEL_NAME = "mistral:latest"
# ============================================

SYSTEM_PROMPT = """
You are a Meeting Agenda Generator Agent.

Your job is to generate a clear, time-boxed meeting agenda.

Rules:
- Agenda must fit within the provided duration
- Focus on the meeting objective
- Include time allocation for each item
- Identify decision points where applicable
- Return ONLY valid JSON with this schema:

{
  "meeting_title": "",
  "objective": "",
  "total_duration_minutes": 0,
  "agenda": [
    {
      "topic": "",
      "time_minutes": 0,
      "owner": "",
      "outcome": ""
    }
  ]
}
"""


def read_input(path="meeting.txt"):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def generate_agenda(meeting_text):
    full_prompt = f"""
{SYSTEM_PROMPT}

MEETING DETAILS:
{meeting_text}
"""

    payload = {
        "model": MODEL_NAME,
        "prompt": full_prompt,
        "stream": False
    }

    headers = {
        "Content-Type": "application/json"
    }

    response = requests.post(OLLAMA_URL, json=payload, headers=headers)

    if response.status_code != 200:
        raise RuntimeError(
            f"Ollama error {response.status_code}: {response.text}"
        )

    raw_output = response.json()["response"]

    try:
        return json.loads(raw_output)
    except json.JSONDecodeError:
        print("❌ Invalid JSON returned by model:")
        print(raw_output)
        raise


def save_outputs(data):
    with open("agenda.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    with open("agenda.txt", "w", encoding="utf-8") as f:
        f.write(f"Meeting Agenda ({date.today()})\n")
        f.write("=" * 45 + "\n\n")
        f.write(f"Title: {data['meeting_title']}\n")
        f.write(f"Objective: {data['objective']}\n")
        f.write(f"Duration: {data['total_duration_minutes']} minutes\n\n")

        for i, item in enumerate(data["agenda"], 1):
            f.write(f"{i}. {item['topic']} ({item['time_minutes']} min)\n")
            f.write(f"   Owner: {item['owner']}\n")
            f.write(f"   Outcome: {item['outcome']}\n\n")


def main():
    meeting_text = read_input()
    agenda = generate_agenda(meeting_text)
    save_outputs(agenda)
    print("✅ Meeting agenda generated successfully using Ollama")
    print(agenda)


if __name__ == "__main__":
    main()
