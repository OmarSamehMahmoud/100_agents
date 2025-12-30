import json
from datetime import date
import requests

# ================== CONFIG ==================
OLLAMA_URL = "http://localhost:11434"
CHAT_MODEL = "mistral:latest"
# ============================================

SYSTEM_PROMPT = """
You are a Grammar Correction Agent.

Rules:
- Correct grammar, spelling, and punctuation
- Improve clarity while preserving original meaning
- Do NOT rewrite content or change tone
- Do NOT add new information
- Keep edits minimal

Return ONLY valid JSON with this schema:

{
  "corrected_text": "",
  "notes": []
}
"""

# Define ALL functions first
def read_input(path="input.txt"):
    """Read text from input file"""
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

def correct_text(raw_text):
    """Correct grammar using Ollama"""
    prompt = f"""
RESUME:
{raw_text}

JOB DESCRIPTION:
{raw_text}
"""
    full_prompt = f"{SYSTEM_PROMPT}\n\n{prompt}"
    
    payload = {
        "model": CHAT_MODEL,
        "prompt": full_prompt,
        "stream": False,
        "options": {
            "temperature": 0.1,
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
            "corrected_text": raw_output,
            "notes": ["Grammar corrected"]
        }

def save_outputs(data):
    """Save corrected text to files"""
    with open("corrected.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    with open("corrected.txt", "w", encoding="utf-8") as f:
        f.write(f"Corrected Text ({date.today()})\n")
        f.write("=" * 45 + "\n\n")
        f.write(data.get("corrected_text", "") + "\n")

def main():
    """Main function"""
    try:
        # Read input
        raw_text = read_input()
        
        # Correct text
        corrected = correct_text(raw_text)
        
        # Save outputs
        save_outputs(corrected)
        
        print("✅ Grammar correction complete.")
        print("\nCorrected text preview:")
        print("-" * 40)
        print(corrected.get("corrected_text", "")[:200] + "...")
        
    except FileNotFoundError:
        print("❌ Error: input.txt file not found.")
        print("\nCreate an input.txt file with text to correct.")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()