import json
import numpy as np
import requests
from datetime import date
from typing import List, Dict, Any

# ================== CONFIG ==================
OLLAMA_URL = "http://localhost:11434"
EMBED_MODEL = "nomic-embed-text"  # Good for embeddings with Ollama
CHAT_MODEL = "mistral:latest"  # or "llama3.2", "phi3", etc.
# ============================================

def embed_texts(texts: List[str]) -> List[List[float]]:
    """Get embeddings from Ollama"""
    embeddings = []
    for text in texts:
        payload = {
            "model": EMBED_MODEL,
            "prompt": text
        }
        response = requests.post(f"{OLLAMA_URL}/api/embeddings", json=payload)
        
        if response.status_code != 200:
            raise RuntimeError(f"Ollama embedding error {response.status_code}: {response.text}")
        
        data = response.json()
        embeddings.append(data["embedding"])
    
    return embeddings


def chat_completion(prompt: str) -> str:
    """Get chat completion from Ollama"""
    payload = {
        "model": CHAT_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.2
        }
    }
    
    response = requests.post(f"{OLLAMA_URL}/api/generate", json=payload)
    
    if response.status_code != 200:
        raise RuntimeError(f"Ollama chat error {response.status_code}: {response.text}")
    
    return response.json()["response"]


def read_notes(path="notes.txt"):
    with open(path, "r", encoding="utf-8") as f:
        return [line.strip() for line in f.readlines() if line.strip()]


def cosine_similarity(a, b):
    a = np.array(a)
    b = np.array(b)
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))


def store_knowledge(chunks, embeddings):
    records = []
    for text, emb in zip(chunks, embeddings):
        records.append({
            "text": text,
            "embedding": emb,
            "created": date.today().isoformat()
        })
    with open("knowledge.json", "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2)
    return records


def load_knowledge():
    with open("knowledge.json", "r", encoding="utf-8") as f:
        return json.load(f)


def retrieve(query, records, top_k=3):
    query_emb = embed_texts([query])[0]
    scored = []
    for r in records:
        score = cosine_similarity(query_emb, r["embedding"])
        scored.append((score, r["text"]))
    scored.sort(reverse=True)
    return [text for _, text in scored[:top_k]]


def answer_query(query, contexts):
    prompt = f"""
Answer the following question using ONLY the provided notes.

Notes:
{chr(10).join(contexts)}

Question:
{query}
"""
    return chat_completion(prompt)


def main():
    print("Ingesting notes...")
    chunks = read_notes()
    embeddings = embed_texts(chunks)
    records = store_knowledge(chunks, embeddings)

    print("Knowledge base ready.")
    
    while True:
        query = input("\nAsk a question (or 'quit' to exit): ").strip()
        if query.lower() in ['quit', 'exit', 'q']:
            break
            
        top_contexts = retrieve(query, records)
        answer = answer_query(query, top_contexts)

        print("\nAnswer:")
        print(answer)


if __name__ == "__main__":
    main()