import json
import re
from datetime import date
import requests

# ================== CONFIG ==================
OLLAMA_URL = "http://localhost:11434"
CHAT_MODEL = "mistral:latest"
# ============================================

SYSTEM_PROMPT = """
You are an FAQ Generation Agent.

Rules:
- Generate clear, relevant FAQs
- Focus on real user concerns
- Avoid marketing language
- Keep answers concise and honest
- Generate 5-10 relevant FAQ pairs

Return ONLY valid JSON with this schema:

{
  "faqs": [
    {
      "question": "Clear question text",
      "answer": "Concise, helpful answer"
    }
  ]
}

IMPORTANT: Return ONLY the JSON object, no additional text.
"""

# ========== FUNCTION DEFINITIONS ==========
# 1. FIRST define all helper functions

def read_input(path="input.txt"):
    """Read text from input file"""
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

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

def generate_faqs(prompt_text):
    """Generate FAQs using Ollama"""
    
    prompt = f"""
Please generate a set of frequently asked questions (FAQs) based on the following topic or product information:

TOPIC/INFORMATION:
{prompt_text}

Generate 5-10 relevant FAQ pairs that address real user concerns. For each FAQ:
1. Question should be clear and reflect common user queries
2. Answer should be concise, honest, and helpful
3. Avoid marketing language or hype
4. Focus on practical information users actually need

Make the FAQs comprehensive and cover different aspects of the topic.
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
    
    raw_output = response.json()["response"]
    
    # Extract JSON from response
    json_data = extract_json_from_response(raw_output)
    
    if json_data and "faqs" in json_data:
        # Validate and enrich the data
        json_data.setdefault("faqs", [])
        
        # Ensure all FAQs have required fields
        for faq in json_data["faqs"]:
            faq.setdefault("question", "Question")
            faq.setdefault("answer", "Answer")
        
        return json_data
    else:
        # Fallback response
        print("⚠️  Could not parse FAQs from model response")
        return {
            "faqs": [
                {
                    "question": "What is this about?",
                    "answer": "This is a FAQ about the provided topic."
                }
            ]
        }

def save_outputs(data):
    """Save FAQ outputs to files"""
    
    # Save as JSON
    with open("faq.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    # Save as formatted text
    with open("faq.txt", "w", encoding="utf-8") as f:
        f.write(f"📋 FREQUENTLY ASKED QUESTIONS ({date.today()})\n")
        f.write("=" * 60 + "\n\n")
        
        faqs = data.get("faqs", [])
        if not faqs:
            f.write("No FAQs were generated.\n")
            return
        
        f.write(f"Total FAQs: {len(faqs)}\n\n")
        
        for i, faq in enumerate(faqs, 1):
            f.write(f"Q{i}. {faq.get('question', '')}\n")
            f.write(f"A: {faq.get('answer', '')}\n\n")
        
        f.write("=" * 60 + "\n")
        f.write("💡 TIPS FOR USE:\n")
        f.write("• Add these to your website's FAQ section\n")
        f.write("• Customize answers with your specific details\n")
        f.write("• Organize by category if you have many FAQs\n")
        f.write("• Update regularly based on new customer questions\n")

# ========== MAIN FUNCTION ==========
# 2. THEN define the main function (which calls the other functions)

def main():
    """Main function to run FAQ generation"""
    try:
        print("❓ FAQ Generation Agent")
        print("=" * 30)
        
        # Read input - THIS CALLS read_input() WHICH IS NOW DEFINED
        print("\n📖 Reading input.txt...")
        prompt_text = read_input()
        
        print(f"🤔 Generating FAQs using {CHAT_MODEL}...")
        faqs = generate_faqs(prompt_text)
        
        print("💾 Saving outputs...")
        save_outputs(faqs)
        
        faq_count = len(faqs.get("faqs", []))
        print(f"\n✅ FAQ generation complete!")
        print(f"📊 FAQs generated: {faq_count}")
        print(f"💾 Saved to: faq.json and faq.txt")
        
        # Show preview
        if faq_count > 0:
            print(f"\n📋 Preview of first 3 FAQs:")
            for i, faq in enumerate(faqs["faqs"][:3], 1):
                question_preview = faq["question"][:60] + "..." if len(faq["question"]) > 60 else faq["question"]
                print(f"  {i}. Q: {question_preview}")
        
    except FileNotFoundError:
        print(f"\n❌ Error: input.txt file not found.")
        print(f"\n📝 Creating example input.txt file...")
            
    except Exception as e:
        print(f"\n❌ Error: {e}")

# ========== ENTRY POINT ==========
# 3. FINALLY run the main function when script is executed
if __name__ == "__main__":
    main()