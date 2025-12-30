import json
from datetime import date
import requests

# ================== CONFIG ==================
OLLAMA_URL = "http://localhost:11434"
CHAT_MODEL = "mistral:latest"
# ============================================

SYSTEM_PROMPT = """
You are a Tone Rewriting Agent.

Rules:
- Rewrite the text to match the requested tone
- Preserve original meaning exactly
- Do NOT add or remove information
- Do NOT exaggerate emotion
- Keep output natural and professional

Return ONLY valid JSON with this schema:

{
  "rewritten_text": "",
  "tone_applied": ""
}
"""

# Define ALL functions in correct order
def read_input(path="input.txt"):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

def rewrite_text(text):
    full_prompt = f"{SYSTEM_PROMPT}\n\nTEXT TO REWRITE:\n{text}"
    
    payload = {
        "model": CHAT_MODEL,
        "prompt": full_prompt,
        "stream": False,
        "options": {
            "temperature": 0.25,
            "num_predict": 1000
        }
    }
    
    response = requests.post(f"{OLLAMA_URL}/api/generate", json=payload)
    
    if response.status_code != 200:
        raise RuntimeError(f"Ollama error {response.status_code}: {response.text}")
    
    raw_output = response.json()["response"].strip()
    
    # Try to extract JSON
    try:
        return json.loads(raw_output)
    except json.JSONDecodeError:
        # Simple fallback
        return {
            "rewritten_text": raw_output,
            "tone_applied": "adjusted"
        }

def save_outputs(data):
    with open("rewritten.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    with open("rewritten.txt", "w", encoding="utf-8") as f:
        f.write(f"Tone-Rewritten Text ({date.today()})\n")
        f.write("=" * 45 + "\n\n")
        f.write(data.get("rewritten_text", "") + "\n")

def main():
    """Main function"""
    try:
        # Read input
        raw = read_input()
        
        # Rewrite text
        rewritten = rewrite_text(raw)
        
        # Save outputs
        save_outputs(rewritten)
        
        print("✅ Tone rewriting complete.")
        print(f"\nApplied tone: {rewritten.get('tone_applied', 'Unknown')}")
        
    except FileNotFoundError:
        print("❌ Error: input.txt file not found.")
        print("\nCreate an input.txt file with text to rewrite.")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()