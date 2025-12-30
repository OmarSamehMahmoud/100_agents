import json
import requests
from datetime import date

# ================== CONFIG ==================
OLLAMA_URL = "http://localhost:11434"
CHAT_MODEL = "mistral:latest"
# ============================================

SYSTEM_PROMPT = """
You are a Resume Optimization Agent.

Your goals:
- Rewrite resume bullets to emphasize measurable impact
- Align content with the target role
- Preserve factual accuracy (do not invent experience)
- Keep language ATS-friendly and concise

Return ONLY valid JSON with this schema:

{
  "optimized_experience": [],
  "optimized_skills": [],
  "summary_suggestion": ""
}
"""

def read_file(path):
    """Read content from a text file"""
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

def optimize_resume(resume_text, job_text):
    """Optimize resume content for target job using Ollama"""
    prompt = f"""
RESUME:
{resume_text}

TARGET ROLE:
{job_text}
"""
    full_prompt = f"{SYSTEM_PROMPT}\n\n{prompt}"
    
    payload = {
        "model": CHAT_MODEL,
        "prompt": full_prompt,
        "stream": False,
        "options": {
            "temperature": 0.3,
            "num_predict": 2000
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
        "optimized_experience": [],
        "optimized_skills": [],
        "summary_suggestion": ""
    }

def save_outputs(data):
    """Save optimized resume outputs to files"""
    with open("resume_optimized.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    with open("resume_optimized.txt", "w", encoding="utf-8") as f:
        f.write(f"Optimized Resume Output ({date.today()})\n")
        f.write("=" * 45 + "\n\n")

        f.write("Optimized Experience:\n")
        for b in data.get("optimized_experience", []):
            f.write(f"- {b}\n")

        f.write("\nOptimized Skills:\n")
        for s in data.get("optimized_skills", []):
            f.write(f"- {s}\n")

        f.write("\nSummary Suggestion:\n")
        f.write(data.get("summary_suggestion", "") + "\n")

def main():
    """Main function - simplified version"""
    try:
        # Read input files
        resume_text = read_file("resume.txt")
        job_text = read_file("job.txt")
        
        # Optimize resume
        optimized = optimize_resume(resume_text, job_text)
        
        # Save outputs
        save_outputs(optimized)
        
        print("✅ Resume optimization complete.")
        print(f"📊 Optimized experience bullets: {len(optimized.get('optimized_experience', []))}")
        print(f"🛠️  Optimized skills: {len(optimized.get('optimized_skills', []))}")
        
    except FileNotFoundError as e:
        print(f"❌ Error: File '{e.filename}' not found.")
        print("Please create 'resume.txt' and 'job.txt' files.")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()