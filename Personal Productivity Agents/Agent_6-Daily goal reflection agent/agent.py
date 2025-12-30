import json
from datetime import date
import requests

# ================== CONFIG ==================
OLLAMA_URL = "http://localhost:11434"
CHAT_MODEL = "mistral:latest"  # or "llama3.2", "phi3", etc.
# ============================================

SYSTEM_PROMPT = """
You are a Daily Goal Reflection Agent.

Your task:
- Compare planned goals with actual outcomes
- Identify what was completed and what was missed
- Analyze reasons for misses
- Extract insights and lessons
- Provide 2–3 actionable suggestions for tomorrow

Return ONLY valid JSON with this schema:

{
  "summary": "",
  "completed_goals": [],
  "missed_goals": [],
  "insights": [],
  "lessons_learned": [],
  "tomorrow_suggestions": []
}
"""

def read_day(path="day.txt"):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

def reflect(day_text):
    # Combine system prompt and user input
    full_prompt = f"{SYSTEM_PROMPT}\n\nDAILY RECORD:\n{day_text}"
    
    payload = {
        "model": CHAT_MODEL,
        "prompt": full_prompt,
        "stream": False,
        "options": {
            "temperature": 0.3
        }
    }
    
    headers = {
        "Content-Type": "application/json"
    }
    
    response = requests.post(f"{OLLAMA_URL}/api/generate", json=payload, headers=headers)
    
    if response.status_code != 200:
        raise RuntimeError(f"Ollama error {response.status_code}: {response.text}")
    
    raw_output = response.json()["response"]
    
    # Try to extract JSON from the response (LLMs sometimes add extra text)
    try:
        # Find JSON pattern in the response
        json_start = raw_output.find('{')
        json_end = raw_output.rfind('}') + 1
        
        if json_start >= 0 and json_end > json_start:
            json_str = raw_output[json_start:json_end]
            return json.loads(json_str)
        else:
            # If no braces found, try parsing the whole response
            return json.loads(raw_output)
    except json.JSONDecodeError as e:
        print("⚠️  Could not parse JSON directly, attempting to fix common issues...")
        print(f"Raw output: {raw_output[:200]}...")
        
        # Try to clean the response
        cleaned = raw_output.strip()
        # Remove markdown code blocks if present
        if cleaned.startswith('```json'):
            cleaned = cleaned[7:]
        if cleaned.startswith('```'):
            cleaned = cleaned[3:]
        if cleaned.endswith('```'):
            cleaned = cleaned[:-3]
        
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            print("❌ Failed to parse JSON. The model returned:")
            print(raw_output)
            raise

def save_outputs(data):
    with open("reflection.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    with open("reflection.txt", "w", encoding="utf-8") as f:
        f.write(f"Daily Reflection ({date.today()})\n")
        f.write("=" * 45 + "\n\n")

        f.write("SUMMARY:\n")
        f.write(data.get("summary", "No summary provided") + "\n\n")

        f.write("COMPLETED GOALS:\n")
        for g in data.get("completed_goals", []):
            f.write(f"- {g}\n")

        f.write("\nMISSED GOALS:\n")
        for g in data.get("missed_goals", []):
            f.write(f"- {g}\n")

        f.write("\nINSIGHTS:\n")
        for i in data.get("insights", []):
            f.write(f"- {i}\n")

        f.write("\nLESSONS LEARNED:\n")
        for l in data.get("lessons_learned", []):
            f.write(f"- {l}\n")

        f.write("\nSUGGESTIONS FOR TOMORROW:\n")
        for s in data.get("tomorrow_suggestions", []):
            f.write(f"- {s}\n")

def main():
    try:
        day_text = read_day()
        print("Reflecting on your day...")
        reflection = reflect(day_text)
        save_outputs(reflection)
        print("✅ Daily reflection generated successfully using Ollama.")
        print("\nSummary:", reflection.get("summary", "No summary"))
        
    except FileNotFoundError:
        print("❌ Error: day.txt file not found.")
        print("Please create a day.txt file with your daily goals and outcomes.")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()