import json
import re
from datetime import date
import requests

# ================== CONFIG ==================
OLLAMA_URL = "http://localhost:11434"
CHAT_MODEL = "mistral:latest"  # Good for structured JSON output
# ============================================

SYSTEM_PROMPT = """
You are a Note-to-Action Item Agent.

Your job:
- Extract ONLY actionable tasks from the notes
- Ignore ideas, opinions, or decisions without actions
- Identify owner if mentioned; otherwise use "Unassigned"
- Suggest a deadline if implied; otherwise "Not specified"
- Assign priority: Low, Medium, or High

Return ONLY valid JSON with this schema:

{
  "actions": [
    {
      "action": "",
      "owner": "",
      "deadline": "",
      "priority": "",
      "source_context": ""
    }
  ]
}

IMPORTANT: Return ONLY the JSON object, no additional text, no markdown formatting.
"""

def read_notes(path="notes.txt"):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

def extract_actions(notes_text):
    # Combine system prompt and user input
    full_prompt = f"{SYSTEM_PROMPT}\n\nNOTES TO ANALYZE:\n{notes_text}"
    
    payload = {
        "model": CHAT_MODEL,
        "prompt": full_prompt,
        "stream": False,
        "options": {
            "temperature": 0.2,
            "num_predict": 1500  # Allow enough tokens for JSON output
        }
    }
    
    response = requests.post(f"{OLLAMA_URL}/api/generate", json=payload)
    
    if response.status_code != 200:
        raise RuntimeError(f"Ollama error {response.status_code}: {response.text}")
    
    raw_output = response.json()["response"]
    
    # Try to extract JSON from the response
    json_data = extract_json_from_response(raw_output)
    
    # Validate and clean the extracted data
    if json_data and "actions" in json_data:
        # Ensure all actions have required fields
        for action in json_data["actions"]:
            action.setdefault("owner", "Unassigned")
            action.setdefault("deadline", "Not specified")
            action.setdefault("priority", "Medium")
            action.setdefault("source_context", "")
            
            # Ensure priority is one of the valid values
            if action["priority"] not in ["Low", "Medium", "High"]:
                action["priority"] = "Medium"
        
        return json_data
    else:
        # If extraction failed, create a fallback
        print("⚠️  Could not extract actions from model response")
        print(f"Raw output preview: {raw_output[:200]}...")
        return {"actions": []}

def extract_json_from_response(text):
    """Extract JSON from model response, handling various formats."""
    
    # Clean the text
    text = text.strip()
    
    # Try direct JSON parsing first
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    
    # Try to remove markdown code blocks
    if text.startswith('```json'):
        text = text[7:].strip()
    elif text.startswith('```'):
        text = text[3:].strip()
    
    if text.endswith('```'):
        text = text[:-3].strip()
    
    # Try parsing again after cleaning
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    
    # Use regex to find JSON object
    json_pattern = r'\{[^{}]*\{[^{}]*\}[^{}]*\}|(\{[^{}]*\})'
    matches = re.finditer(json_pattern, text, re.DOTALL)
    
    for match in matches:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            continue
    
    # Last resort: find anything that looks like JSON
    start_idx = text.find('{')
    end_idx = text.rfind('}')
    
    if start_idx >= 0 and end_idx > start_idx:
        try:
            return json.loads(text[start_idx:end_idx+1])
        except json.JSONDecodeError:
            pass
    
    return None

def save_outputs(data):
    with open("actions.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    with open("actions.txt", "w", encoding="utf-8") as f:
        f.write(f"Extracted Action Items ({date.today()})\n")
        f.write("=" * 45 + "\n\n")

        actions = data.get("actions", [])
        
        if not actions:
            f.write("No actionable items found in the notes.\n")
            return
        
        for i, a in enumerate(actions, 1):
            f.write(f"{i}. {a.get('action', 'No action specified')}\n")
            f.write(f"   Owner: {a.get('owner', 'Unassigned')}\n")
            f.write(f"   Deadline: {a.get('deadline', 'Not specified')}\n")
            f.write(f"   Priority: {a.get('priority', 'Medium')}\n")
            
            source = a.get('source_context', '')
            if source:
                f.write(f"   Source: {source}\n")
            f.write("\n")

def main():
    try:
        notes_text = read_notes()
        print("Analyzing notes for action items...")
        actions = extract_actions(notes_text)
        save_outputs(actions)
        
        action_count = len(actions.get("actions", []))
        print(f"✅ {action_count} action item(s) extracted successfully using Ollama.")
        
        if action_count > 0:
            print("\nExtracted actions:")
            for i, a in enumerate(actions["actions"], 1):
                print(f"{i}. {a['action']} ({a['priority']} priority)")
        
    except FileNotFoundError:
        print("❌ Error: notes.txt file not found.")
        print("Please create a notes.txt file with your meeting notes.")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()