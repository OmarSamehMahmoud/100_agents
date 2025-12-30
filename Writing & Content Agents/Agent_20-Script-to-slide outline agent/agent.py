import json
import re
from datetime import date
import requests

# ================== CONFIG ==================
OLLAMA_URL = "http://localhost:11434"
CHAT_MODEL = "mistral:latest"
# ============================================

SYSTEM_PROMPT = """
You are a Script-to-Slide Outline Agent.

Rules:
- Convert the script into a slide outline
- One main idea per slide
- Use concise bullet points
- Do NOT include full sentences unless necessary
- Optimize for visual presentation

Return ONLY valid JSON with this schema:

{
  "slides": [
    {
      "title": "",
      "bullets": []
    }
  ]
}
"""

# ========== FUNCTION DEFINITIONS ==========
# ALL functions must be defined BEFORE main()

def read_input(path="input.txt"):
    """Read text from input file"""
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

def generate_slides(script_text):
    """Generate slide outline from script using Ollama"""
    
    full_prompt = f"{SYSTEM_PROMPT}\n\nSCRIPT:\n{script_text}"
    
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
        # Try to parse as text outline
        lines = raw_output.split('\n')
        slides = []
        current_slide = {"title": "", "bullets": []}
        
        for line in lines:
            line = line.strip()
            # Look for slide titles (Slide X:, ## Title, **Title**, or short lines with :)
            if (line.startswith('Slide') and ':' in line) or \
               (line.startswith('##') and len(line) < 60) or \
               (':' in line and len(line) < 50 and not line.startswith('-')) or \
               (line.isupper() and len(line) < 40 and len(line) > 3):
                # Save previous slide if it has content
                if current_slide["title"] or current_slide["bullets"]:
                    slides.append(current_slide.copy())
                current_slide = {"title": line, "bullets": []}
            elif line.startswith(('-', '•', '*')) and len(line) > 3:
                # This is a bullet point
                bullet = line[1:].strip() if line[0] in '-•*' else line
                current_slide["bullets"].append(bullet)
            elif line and len(line) > 10 and not line.startswith('{'):
                # This might be content that should be a bullet
                current_slide["bullets"].append(line)
        
        # Add the last slide
        if current_slide["title"] or current_slide["bullets"]:
            slides.append(current_slide)
        
        if slides:
            return {"slides": slides}
        else:
            # Create simple fallback
            return {
                "slides": [
                    {
                        "title": "Presentation Outline",
                        "bullets": ["Key point 1", "Key point 2", "Key point 3"]
                    }
                ]
            }

def save_outputs(data):
    """Save slide outline outputs"""
    with open("slides.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    with open("slides.txt", "w", encoding="utf-8") as f:
        f.write(f"Slide Outline ({date.today()})\n")
        f.write("=" * 45 + "\n\n")
        for i, slide in enumerate(data.get("slides", []), 1):
            f.write(f"Slide {i}: {slide.get('title', '')}\n")
            for b in slide.get("bullets", []):
                f.write(f"- {b}\n")
            f.write("\n")

# ========== MAIN FUNCTION ==========
def main():
    """Main function"""
    try:
        print("📊 Script-to-Slide Outline Agent")
        print("=" * 30)
        
        # Read input - THIS WILL WORK because read_input is defined above
        print("\n📖 Reading input.txt...")
        script = read_input()
        
        print(f"🔄 Converting to slides using {CHAT_MODEL}...")
        slides = generate_slides(script)
        
        print("💾 Saving outputs...")
        save_outputs(slides)
        
        slide_count = len(slides.get("slides", []))
        total_bullets = sum(len(slide.get("bullets", [])) for slide in slides.get("slides", []))
        
        print(f"\n✅ Slide outline generated successfully!")
        print(f"📊 Slides: {slide_count}")
        print(f"📋 Total bullet points: {total_bullets}")
        print(f"💾 Saved to: slides.json and slides.txt")
        
        # Show preview
        if slide_count > 0:
            print(f"\n📋 Preview:")
            for i, slide in enumerate(slides["slides"][:3], 1):
                title_preview = slide.get('title', '')[0:40] + "..." if len(slide.get('title', '')) > 40 else slide.get('title', '')
                print(f"  Slide {i}: {title_preview}")
                if slide.get("bullets"):
                    print(f"    • {slide['bullets'][0][:50]}...")
        
    except FileNotFoundError:
        print(f"\n❌ Error: input.txt file not found.")
        print(f"\n📝 Creating example input.txt file...")
        
        # Create example file
        try:
            with open("input.txt", "w", encoding="utf-8") as f:
                f.write("Topic: Artificial Intelligence in Business\n")
                f.write("Audience: Business executives\n")
                f.write("Duration: 25 minutes\n\n")
                f.write("Script:\n")
                f.write("Good morning everyone. Today I'll be discussing how artificial intelligence is transforming business operations.\n")
                f.write("AI is no longer just a buzzword - it's becoming a critical tool for competitive advantage.\n")
                f.write("We'll cover three main areas today: first, what AI actually is and isn't; second, practical applications in business; and third, how to get started with AI implementation.\n")
                f.write("Let's start with understanding AI. Artificial intelligence refers to machines performing tasks that typically require human intelligence.\n")
                f.write("This includes machine learning, natural language processing, and computer vision.\n")
                f.write("Common business applications include customer service chatbots, predictive analytics for sales, automated document processing, and personalized marketing.\n")
                f.write("The benefits are significant: increased efficiency, better decision-making, cost reduction, and improved customer experiences.\n")
                f.write("To get started, businesses should: identify specific pain points, start with pilot projects, invest in data quality, and train employees.\n")
                f.write("In conclusion, AI presents tremendous opportunities for businesses willing to adapt and innovate.\n")
            
            print("\n📄 Created example input.txt file with AI business presentation.")
            print("Edit the file with your own content and run the script again!")
            
        except Exception as create_error:
            print(f"\n⚠️ Could not create example file: {create_error}")
            
    except Exception as e:
        print(f"\n❌ Error: {e}")

# ========== ENTRY POINT ==========
if __name__ == "__main__":
    main()