import json
import requests
from datetime import date

# ================== CONFIG ==================
OLLAMA_URL = "http://localhost:11434"
CHAT_MODEL = "mistral:latest"
# ============================================

SYSTEM_PROMPT = """
You are a Cover Letter Writing Agent.

Your goals:
- Write a concise, role-specific cover letter
- Align experience with the job requirements
- Preserve factual accuracy (do not invent experience)
- Maintain a professional, human tone
- Keep length to 3–4 short paragraphs

Return ONLY valid JSON with this schema:

{
  "company": "",
  "role": "",
  "cover_letter": ""
}
"""

def read_file(path):
    """Read content from a text file"""
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

def generate_cover_letter(resume_text, job_text):
    """Generate cover letter using Ollama"""
    prompt = f"""
RESUME:
{resume_text}

JOB DESCRIPTION:
{job_text}
"""
    full_prompt = f"{SYSTEM_PROMPT}\n\n{prompt}"
    
    payload = {
        "model": CHAT_MODEL,
        "prompt": full_prompt,
        "stream": False,
        "options": {
            "temperature": 0.35,
            "num_predict": 1500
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
        # Try to find JSON in the output
        import re
        match = re.search(r'\{.*\}', raw_output, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except:
                pass
    
    # Fallback
    return {
        "company": "Company",
        "role": "Position",
        "cover_letter": ""
    }

def save_outputs(data):
    """Save cover letter outputs"""
    with open("cover_letter.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    with open("cover_letter.txt", "w", encoding="utf-8") as f:
        f.write(f"Cover Letter — {data.get('role', 'Position')} at {data.get('company', 'Company')}\n")
        f.write("=" * 50 + "\n\n")
        f.write(data.get("cover_letter", "") + "\n")

def main():
    """Main function - simplified version"""
    try:
        # Read input files
        resume_text = read_file("resume.txt")
        job_text = read_file("job.txt")
        
        # Generate cover letter
        letter = generate_cover_letter(resume_text, job_text)
        
        # Save outputs
        save_outputs(letter)
        
        print("✅ Cover letter generated successfully.")
        print(f"🏢 Company: {letter.get('company', 'N/A')}")
        print(f"💼 Role: {letter.get('role', 'N/A')}")
        
    except FileNotFoundError as e:
        print(f"❌ Error: File not found - {e}")
        print("Please create 'resume.txt' and 'job.txt' files.")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()