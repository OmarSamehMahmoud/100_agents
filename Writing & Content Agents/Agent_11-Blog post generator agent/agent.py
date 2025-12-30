import json
import re
from datetime import date
import requests

# ================== CONFIG ==================
OLLAMA_URL = "http://localhost:11434"
CHAT_MODEL = "mistral:latest"  # or "llama3.2:latest", "qwen2.5:7b", etc.
# ============================================

SYSTEM_PROMPT = """
You are a Blog Post Generator Agent.

Your job:
- Generate a well-structured blog post
- Adapt tone and depth to the target audience
- Use clear section headers
- Keep writing concise and readable
- Avoid fluff and repetition

Return ONLY valid JSON with this schema:

{
  "title": "",
  "sections": [
    {
      "header": "",
      "content": ""
    }
  ],
  "conclusion": ""
}

IMPORTANT: Return ONLY the JSON object, no additional text, no markdown formatting.
"""

def read_blog_input(path="blog.txt"):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

def generate_blog(blog_instructions):
    # Combine system prompt and user input
    full_prompt = f"{SYSTEM_PROMPT}\n\nBLOG INSTRUCTIONS:\n{blog_instructions}"
    
    payload = {
        "model": CHAT_MODEL,
        "prompt": full_prompt,
        "stream": False,
        "options": {
            "temperature": 0.4,
            "num_predict": 2000  # Allow enough tokens for longer blog posts
        }
    }
    
    response = requests.post(f"{OLLAMA_URL}/api/generate", json=payload)
    
    if response.status_code != 200:
        raise RuntimeError(f"Ollama error {response.status_code}: {response.text}")
    
    raw_output = response.json()["response"]
    
    # Extract JSON from response
    json_data = extract_json_from_response(raw_output)
    
    if json_data:
        # Validate and enrich the blog data
        json_data.setdefault("title", "Untitled Blog Post")
        json_data.setdefault("sections", [])
        json_data.setdefault("conclusion", "")
        
        # Ensure all sections have required fields
        for section in json_data["sections"]:
            section.setdefault("header", "Untitled Section")
            section.setdefault("content", "")
        
        return json_data
    else:
        # Fallback blog structure
        print("⚠️  Could not parse JSON from model response, using fallback")
        print(f"Raw output preview: {raw_output[:200]}...")
        return {
            "title": "Blog Post on " + blog_instructions[:50] + "...",
            "sections": [
                {
                    "header": "Introduction",
                    "content": "This is an automatically generated blog post based on your instructions."
                }
            ],
            "conclusion": "Thank you for reading."
        }

def extract_json_from_response(text):
    """Extract JSON from model response, handling various formats."""
    
    text = text.strip()
    
    # Try direct JSON parsing first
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
    
    # Try parsing again after cleaning
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    
    # Use regex to find JSON object (handling nested structures)
    # This pattern looks for { ... } with possible nested { ... }
    try:
        # Simple approach: find outermost curly braces
        start_idx = text.find('{')
        end_idx = text.rfind('}')
        
        if start_idx >= 0 and end_idx > start_idx:
            # Count braces to ensure we have a complete JSON object
            json_candidate = text[start_idx:end_idx+1]
            # Quick validation: number of { should equal number of }
            if json_candidate.count('{') == json_candidate.count('}'):
                return json.loads(json_candidate)
    except:
        pass
    
    return None

def save_outputs(blog):
    # Save as JSON
    with open("blog.json", "w", encoding="utf-8") as f:
        json.dump(blog, f, indent=2, ensure_ascii=False)
    
    # Save as formatted text
    with open("blog_output.txt", "w", encoding="utf-8") as f:
        f.write(f"{blog['title']}\n")
        f.write("=" * len(blog["title"]) + "\n\n")
        
        # Add date if available
        f.write(f"Date: {date.today()}\n\n")
        
        # Write sections
        for i, section in enumerate(blog.get("sections", []), 1):
            f.write(f"{i}. {section['header']}\n")
            f.write("-" * (len(str(i)) + 2 + len(section['header'])) + "\n")
            f.write(section['content'] + "\n\n")
        
        # Write conclusion
        if blog.get("conclusion"):
            f.write("Conclusion\n")
            f.write("-" * 10 + "\n")
            f.write(blog["conclusion"] + "\n")

def main():
    try:
        instructions = read_blog_input()
        print("Generating blog post with Ollama...")
        blog = generate_blog(instructions)
        save_outputs(blog)
        
        print(f"✅ Blog post generated successfully!")
        print(f"📝 Title: {blog['title']}")
        print(f"📊 Sections: {len(blog.get('sections', []))}")
        print(f"💾 Saved to: blog.json and blog_output.txt")
        
        # Show preview
        print("\n📄 Preview (first section):")
        if blog.get("sections"):
            first_section = blog["sections"][0]
            preview = first_section['content'][:150] + "..." if len(first_section['content']) > 150 else first_section['content']
            print(f"{first_section['header']}: {preview}")
        
    except FileNotFoundError:
        print("❌ Error: blog.txt file not found.")
        print("Please create a blog.txt file with your blog instructions.")
        print("\nExample blog.txt content:")
        print("-" * 40)
        print("Topic: The Benefits of Meditation\nAudience: Beginners\nLength: Medium\nTone: Friendly and informative")
        print("-" * 40)
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()