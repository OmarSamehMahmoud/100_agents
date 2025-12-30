import json
import re
import sys
from datetime import date
import requests

# ================== CONFIG ==================
OLLAMA_URL = "http://localhost:11434"
CHAT_MODEL = "mistral:latest"
# ============================================

def read_input(path="input.txt"):
    """Read input from a text file"""
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

def generate_linkedin_ideas_advanced(prompt_text):
    """Advanced version with LinkedIn-specific optimizations"""
    
    prompt = f"""
You are a LinkedIn content strategist. Generate 5 high-quality LinkedIn post ideas.

Context/Theme: {prompt_text}

For each idea, provide:
1. A catchy title (5-10 words)
2. A hook that grabs attention in the first line
3. Core message with value proposition (2-3 concise paragraphs)
4. A discussion-oriented CTA that encourages comments
5. 3-5 relevant hashtags (mix of popular and niche)

FORMAT AS JSON:
{{
  "ideas": [
    {{
      "title": "",
      "hook": "",
      "core_message": "",
      "cta": "",
      "hashtags": [],
      "estimated_read_time": "",
      "post_type": "insight/tip/story/question"
    }}
  ]
}}

Make the ideas:
- Professional but engaging
- Industry-relevant
- Actionable or thought-provoking
- Optimized for LinkedIn's algorithm
- Avoid sales pitches and generic advice
"""
    
    payload = {
        "model": CHAT_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.6,  # Slightly higher for creative ideas
            "num_predict": 2000
        }
    }
    
    response = requests.post(f"{OLLAMA_URL}/api/generate", json=payload)
    
    if response.status_code != 200:
        raise RuntimeError(f"Ollama error: {response.text}")
    
    raw_output = response.json()["response"].strip()
    
    # Extract JSON
    try:
        # Find JSON between curly braces
        match = re.search(r'\{.*\}', raw_output, re.DOTALL)
        if match:
            data = json.loads(match.group())
            # Ensure we have ideas
            if "ideas" not in data:
                data["ideas"] = []
            return data
    except:
        pass
    
    # Fallback
    return {
        "ideas": [
            {
                "title": "Professional Growth Tip",
                "hook": "One simple habit transformed my productivity this week...",
                "core_message": "Share your insight here with practical advice.",
                "cta": "What productivity tips have worked for you?",
                "hashtags": ["Productivity", "CareerGrowth", "ProfessionalDevelopment"],
                "estimated_read_time": "2 min",
                "post_type": "tip"
            }
        ]
    }

def save_enhanced_outputs(data):
    """Save outputs with LinkedIn-optimized formatting"""
    
    # Save as JSON
    with open("linkedin_ideas.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    # Save as LinkedIn-ready text
    with open("linkedin_ideas.txt", "w", encoding="utf-8") as f:
        f.write(f"LINKEDIN CONTENT IDEAS - {date.today()}\n")
        f.write("=" * 60 + "\n\n")
        
        for i, idea in enumerate(data.get("ideas", []), 1):
            f.write(f"📌 IDEA #{i}\n")
            f.write(f"Title: {idea.get('title', 'Untitled')}\n")
            f.write(f"Type: {idea.get('post_type', 'insight')}\n")
            f.write(f"Read time: {idea.get('estimated_read_time', '2-3 min')}\n\n")
            
            f.write(f"HOOK:\n{idea.get('hook', '')}\n\n")
            
            f.write(f"CORE CONTENT:\n{idea.get('core_message', '')}\n\n")
            
            f.write(f"CALL TO ACTION:\n{idea.get('cta', '')}\n\n")
            
            hashtags = idea.get("hashtags", [])
            if hashtags:
                f.write(f"HASHTAGS:\n")
                hashtag_line = " ".join([f"#{tag}" for tag in hashtags])
                f.write(f"{hashtag_line}\n")
            
            f.write("\n" + "━" * 60 + "\n\n")
        
        f.write(f"Total ideas generated: {len(data.get('ideas', []))}\n")

def main():
    """Main function with optional command-line arguments"""
    
    # Check for command-line argument
    if len(sys.argv) > 1:
        input_file = sys.argv[1]
    else:
        input_file = "input.txt"
    
    try:
        # Read input
        prompt_text = read_input(input_file)
        print(f"🚀 Generating LinkedIn content ideas using {CHAT_MODEL}...")
        
        # Generate ideas using advanced version
        ideas = generate_linkedin_ideas_advanced(prompt_text)
        
        # Save outputs
        save_enhanced_outputs(ideas)
        
        idea_count = len(ideas.get("ideas", []))
        print(f"✅ Generated {idea_count} LinkedIn post ideas!")
        print(f"💾 Saved to: linkedin_ideas.json and linkedin_ideas.txt")
        
        # Display quick stats
        if idea_count > 0:
            post_types = {}
            for idea in ideas["ideas"]:
                ptype = idea.get("post_type", "unknown")
                post_types[ptype] = post_types.get(ptype, 0) + 1
            
            print("\n📊 Breakdown by post type:")
            for ptype, count in post_types.items():
                print(f"   {ptype.title()}: {count}")
        
    except FileNotFoundError:
        print(f"❌ Error: {input_file} file not found.")
        print("\n📝 Please create an input file with your LinkedIn topic.")
        print("\nExample 'input.txt' content:")
        print("-" * 50)
        print("Topic: Remote work productivity\nAudience: Managers and team leads\nGoal: Generate discussion\nKey themes: Time management, team communication")
        print("-" * 50)
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()