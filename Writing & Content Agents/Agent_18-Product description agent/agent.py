import json
import re
from datetime import date
import requests

# ================== CONFIG ==================
OLLAMA_URL = "http://localhost:11434"
CHAT_MODEL = "mistral:latest"  # or "llama3.2:latest", "phi3:mini", etc.
# ============================================

SYSTEM_PROMPT = """
You are a Product Description Agent.

Rules:
- Write clear, benefit-driven product descriptions
- Map features to outcomes
- Avoid hype or unsupported claims
- Adapt tone to the target audience
- Keep descriptions concise and engaging

Return ONLY valid JSON with this schema:

{
  "product_name": "Descriptive product name",
  "description": "Full product description paragraph",
  "key_benefits": ["benefit 1", "benefit 2", "benefit 3"],
  "ideal_for": "Description of ideal customer or use case",
  "cta": "Call to action text"
}

IMPORTANT: Return ONLY the JSON object, no additional text.
"""

# 1. FIRST define the read_input function
def read_input(path="input.txt"):
    """Read text from input file"""
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

# 2. THEN define the generate_description function
def generate_description(prompt_text):
    """Generate product description using Ollama"""
    
    prompt = f"""
Please create a compelling product description based on the following information:

PRODUCT INFORMATION:
{prompt_text}

Create a description that:
1. Has a clear, appealing product name
2. Includes a comprehensive description paragraph
3. Lists 3-5 key benefits
4. Identifies the ideal customer or use case
5. Includes an effective call to action

Focus on benefits rather than just features. Make it persuasive but honest.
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
        json_data.setdefault("product_name", "Product Name")
        json_data.setdefault("description", "Product description goes here.")
        json_data.setdefault("key_benefits", ["Benefit 1", "Benefit 2", "Benefit 3"])
        json_data.setdefault("ideal_for", "Ideal customer description")
        json_data.setdefault("cta", "Call to action text")
        
        return json_data
    else:
        # Fallback response
        print("⚠️  Could not parse JSON from model response")
        print(f"Raw output preview: {raw_output[:200]}...")
        return {
            "product_name": "Product",
            "description": "A high-quality product designed to meet your needs.",
            "key_benefits": ["Reliable performance", "Easy to use", "Great value"],
            "ideal_for": "Anyone looking for a quality product",
            "cta": "Order now!"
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
    """Save product description outputs to files"""
    
    # Save as JSON
    with open("product_description.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    # Save as formatted text
    with open("product_description.txt", "w", encoding="utf-8") as f:
        product_name = data.get("product_name", "Product")
        
        f.write(f"📦 PRODUCT DESCRIPTION\n")
        f.write("=" * 60 + "\n")
        f.write(f"Date: {date.today()}\n\n")
        
        f.write(f"🏷️  PRODUCT NAME:\n")
        f.write("-" * 20 + "\n")
        f.write(f"{product_name}\n\n")
        
        f.write(f"📝 DESCRIPTION:\n")
        f.write("-" * 15 + "\n")
        f.write(data.get("description", "") + "\n\n")
        
        f.write(f"✨ KEY BENEFITS:\n")
        f.write("-" * 15 + "\n")
        benefits = data.get("key_benefits", [])
        for i, benefit in enumerate(benefits, 1):
            f.write(f"{i}. {benefit}\n")
        
        f.write(f"\n🎯 IDEAL FOR:\n")
        f.write("-" * 12 + "\n")
        f.write(data.get("ideal_for", "") + "\n\n")
        
        f.write(f"📣 CALL TO ACTION:\n")
        f.write("-" * 20 + "\n")
        f.write(data.get("cta", "") + "\n\n")
        
        f.write("=" * 60 + "\n")
        f.write("💡 TIPS FOR USE:\n")
        f.write("• Use this description on your website or product page\n")
        f.write("• Adapt the tone to match your brand voice\n")
        f.write("• Add specific details about your actual product\n")
        f.write("• Include any unique selling points\n")

# 4. FINALLY define the main function
def main():
    """Main function to run product description generation"""
    try:
        print("📦 Product Description Agent")
        print("=" * 30)
        
        # Read input
        print("\n📖 Reading input.txt...")
        prompt_text = read_input()
        
        print(f"✍️  Generating product description using {CHAT_MODEL}...")
        product = generate_description(prompt_text)
        
        print("💾 Saving outputs...")
        save_outputs(product)
        
        print(f"\n✅ Product description generated successfully!")
        print(f"🏷️  Product: {product.get('product_name', 'N/A')}")
        print(f"✨ Benefits: {len(product.get('key_benefits', []))}")
        print(f"💾 Saved to: product_description.json and product_description.txt")
        
        # Show preview
        description = product.get("description", "")
        if description:
            preview = description[:120] + "..." if len(description) > 120 else description
            print(f"\n📝 Description preview: {preview}")
        
        benefits = product.get("key_benefits", [])
        if benefits:
            print(f"\n✨ Top benefits:")
            for i, benefit in enumerate(benefits[:3], 1):
                print(f"  {i}. {benefit}")
        
    except FileNotFoundError:
        print(f"\n❌ Error: input.txt file not found.")
        print(f"\n📝 Please create an 'input.txt' file in the current directory.")
        
        print("\n📄 Example input.txt format:")
        print("-" * 50)
        print("Product: Wireless Bluetooth Headphones")
        print("Features: Noise cancellation, 30-hour battery, foldable design")
        print("Target: Commuters, students, remote workers")
        print("Price range: Mid-range")
        print("Key selling points: Comfort, battery life, sound quality")
        print("-" * 50)
        print("\n📄 Simple format:")
        print("-" * 40)
        print("Wireless Bluetooth headphones with noise cancellation")
        print("-" * 40)
        
        # Create example file
        try:
            with open("input.txt", "w", encoding="utf-8") as f:
                f.write("Product: Wireless Bluetooth Headphones\n")
                f.write("Features:\n")
                f.write("- Active noise cancellation\n")
                f.write("- 30-hour battery life\n")
                f.write("- Foldable design for portability\n")
                f.write("- Comfortable ear cushions\n")
                f.write("- Crystal clear sound quality\n")
                f.write("Target audience: Commuters, students, office workers\n")
                f.write("Key benefits: Comfort, long battery, great sound\n")
            
            print("\n📄 Created example input.txt file.")
            print("Edit it with your product details and run the script again!")
            
        except Exception as create_error:
            print(f"\n⚠️ Could not create example file: {create_error}")
            
    except Exception as e:
        print(f"\n❌ Error: {e}")

# 5. Run the main function when script is executed
if __name__ == "__main__":
    main()