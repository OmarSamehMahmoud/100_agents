import json
import re
from datetime import date
import requests

# ================== CONFIG ==================
OLLAMA_URL = "http://localhost:11434"
CHAT_MODEL = "mistral:latest"  # or "llama3.2:latest", "phi3:mini", etc.
# ============================================

SYSTEM_PROMPT = """
You are an SEO Keyword Expansion Agent.

Rules:
- Expand the seed keyword into relevant SEO terms
- Group keywords by intent and purpose
- Avoid keyword stuffing or spam
- Focus on relevance and clarity
- Provide 5-10 keywords for each category

Return ONLY valid JSON with this schema:

{
  "primary_keywords": ["main keyword 1", "main keyword 2"],
  "supporting_keywords": ["supporting keyword 1", "supporting keyword 2"],
  "long_tail_keywords": ["specific long phrase 1", "specific long phrase 2"],
  "question_keywords": ["question format 1", "question format 2"]
}

IMPORTANT: Return ONLY the JSON object, no additional text.
"""

# 1. FIRST define the read_input function
def read_input(path="input.txt"):
    """Read text from input file"""
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

# 2. THEN define the expand_keywords function
def expand_keywords(prompt_text):
    """Expand SEO keywords using Ollama"""
    
    prompt = f"""
Please expand this seed keyword or topic into SEO keyword categories:

TOPIC/SEED KEYWORD: {prompt_text}

Generate relevant SEO keywords in these categories:
1. PRIMARY KEYWORDS: Main, high-volume keywords related to the topic
2. SUPPORTING KEYWORDS: Related terms that support the primary keywords
3. LONG-TAIL KEYWORDS: Specific, longer phrases with lower competition
4. QUESTION KEYWORDS: Questions people might ask about this topic

Make the keywords relevant, natural, and useful for SEO content creation.
"""
    
    full_prompt = f"{SYSTEM_PROMPT}\n\n{prompt}"
    
    payload = {
        "model": CHAT_MODEL,
        "prompt": full_prompt,
        "stream": False,
        "options": {
            "temperature": 0.4,
            "num_predict": 1500
        }
    }
    
    response = requests.post(f"{OLLAMA_URL}/api/generate", json=payload)
    
    if response.status_code != 200:
        raise RuntimeError(f"Ollama error {response.status_code}: {response.text}")
    
    raw_output = response.json()["response"]
    
    # Extract JSON from response
    json_data = extract_json_from_response(raw_output)
    
    if json_data:
        # Validate and enrich the data
        json_data.setdefault("primary_keywords", [])
        json_data.setdefault("supporting_keywords", [])
        json_data.setdefault("long_tail_keywords", [])
        json_data.setdefault("question_keywords", [])
        
        return json_data
    else:
        # Fallback response
        print("⚠️  Could not parse JSON from model response")
        print(f"Raw output preview: {raw_output[:200]}...")
        return {
            "primary_keywords": [prompt_text],
            "supporting_keywords": [],
            "long_tail_keywords": [],
            "question_keywords": []
        }

def extract_json_from_response(text):
    """Extract JSON from model response"""
    
    text = text.strip()
    
    # Try direct JSON parsing
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    
    # Remove markdown code blocks
    if text.startswith('```json'):
        text = text[7:].strip()
    elif text.startswith('```'):
        text = text[3:].strip()
    
    if text.endswith('```'):
        text = text[:-3].strip()
    
    # Try parsing again
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    
    # Use regex to find JSON
    try:
        # Look for outermost { ... }
        start_idx = text.find('{')
        end_idx = text.rfind('}')
        
        if start_idx >= 0 and end_idx > start_idx:
            json_candidate = text[start_idx:end_idx+1]
            # Quick validation
            if json_candidate.count('{') == json_candidate.count('}'):
                return json.loads(json_candidate)
    except:
        pass
    
    return None

# 3. THEN define the save_outputs function
def save_outputs(data):
    """Save keyword outputs to files"""
    
    # Save as JSON
    with open("keywords.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    # Save as formatted text
    with open("keywords.txt", "w", encoding="utf-8") as f:
        f.write(f"SEO Keyword Expansion ({date.today()})\n")
        f.write("=" * 60 + "\n\n")
        
        # Calculate totals
        total_keywords = (
            len(data.get("primary_keywords", [])) +
            len(data.get("supporting_keywords", [])) +
            len(data.get("long_tail_keywords", [])) +
            len(data.get("question_keywords", []))
        )
        
        f.write(f"📊 TOTAL KEYWORDS GENERATED: {total_keywords}\n\n")
        
        # Primary Keywords
        primary = data.get("primary_keywords", [])
        if primary:
            f.write("🎯 PRIMARY KEYWORDS (Main topics):\n")
            f.write("-" * 35 + "\n")
            for i, keyword in enumerate(primary, 1):
                f.write(f"{i}. {keyword}\n")
            f.write("\n")
        
        # Supporting Keywords
        supporting = data.get("supporting_keywords", [])
        if supporting:
            f.write("🔗 SUPPORTING KEYWORDS (Related terms):\n")
            f.write("-" * 40 + "\n")
            for i, keyword in enumerate(supporting, 1):
                f.write(f"{i}. {keyword}\n")
            f.write("\n")
        
        # Long-tail Keywords
        long_tail = data.get("long_tail_keywords", [])
        if long_tail:
            f.write("📈 LONG-TAIL KEYWORDS (Specific phrases):\n")
            f.write("-" * 45 + "\n")
            for i, keyword in enumerate(long_tail, 1):
                f.write(f"{i}. {keyword}\n")
            f.write("\n")
        
        # Question Keywords
        questions = data.get("question_keywords", [])
        if questions:
            f.write("❓ QUESTION KEYWORDS (FAQ style):\n")
            f.write("-" * 30 + "\n")
            for i, question in enumerate(questions, 1):
                f.write(f"{i}. {question}\n")
            f.write("\n")
        
        f.write("💡 SEO TIPS:\n")
        f.write("-" * 10 + "\n")
        f.write("• Use primary keywords in page titles and headers\n")
        f.write("• Incorporate supporting keywords naturally in content\n")
        f.write("• Long-tail keywords are great for blog posts\n")
        f.write("• Question keywords work well in FAQ sections\n")

# 4. FINALLY define the main function
def main():
    """Main function to run SEO keyword expansion"""
    try:
        print("🔍 SEO Keyword Expansion Agent")
        print("=" * 30)
        
        # Read input
        print("\n📖 Reading input.txt...")
        prompt_text = read_input()
        
        print(f"🔎 Expanding keywords using {CHAT_MODEL}...")
        keywords = expand_keywords(prompt_text)
        
        print("💾 Saving outputs...")
        save_outputs(keywords)
        
        # Calculate totals
        primary_count = len(keywords.get("primary_keywords", []))
        supporting_count = len(keywords.get("supporting_keywords", []))
        long_tail_count = len(keywords.get("long_tail_keywords", []))
        question_count = len(keywords.get("question_keywords", []))
        total_count = primary_count + supporting_count + long_tail_count + question_count
        
        print(f"\n✅ SEO keyword expansion complete!")
        print(f"📊 Keywords generated: {total_count}")
        print(f"  🎯 Primary: {primary_count}")
        print(f"  🔗 Supporting: {supporting_count}")
        print(f"  📈 Long-tail: {long_tail_count}")
        print(f"  ❓ Questions: {question_count}")
        print(f"💾 Saved to: keywords.json and keywords.txt")
        
        # Show preview
        if keywords.get("primary_keywords"):
            print(f"\n🎯 Top primary keywords:")
            for i, kw in enumerate(keywords["primary_keywords"][:3], 1):
                print(f"  {i}. {kw}")
        
    except FileNotFoundError:
        print(f"\n❌ Error: input.txt file not found.")
        print(f"\n📝 Please create an 'input.txt' file in the current directory.")
        
        print("\n📄 Example input.txt content:")
        print("-" * 40)
        print("digital marketing")
        print("-" * 40)
        print("\n📄 Other examples:")
        print("• python programming")
        print("• healthy recipes")
        print("• home workout")
        print("• email marketing tips")
        
        # Create example file
        try:
            with open("input.txt", "w", encoding="utf-8") as f:
                f.write("digital marketing\n")
            
            print("\n📄 Created example input.txt file with 'digital marketing'.")
            print("Edit it with your topic and run the script again!")
            
        except Exception as create_error:
            print(f"\n⚠️ Could not create example file: {create_error}")
            
    except Exception as e:
        print(f"\n❌ Error: {e}")

# 5. Run the main function when script is executed
if __name__ == "__main__":
    main()