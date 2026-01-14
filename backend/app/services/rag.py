import json
from pathlib import Path
from typing import List, Dict

# We will use a simple keyword-based ranker for simplicity and speed in this prototype.
# For production, use ChromaDB + OpenAI Embeddings.

class KnowledgeBase:
    def __init__(self, data_path: Path):
        self.data_path = data_path
        self.documents = []
        self._load_data()

    def _load_data(self):
        if not self.data_path.exists():
            print(f"Warning: Knowledge base not found at {self.data_path}")
            return
        
        with open(self.data_path, "r", encoding="utf-8") as f:
            self.documents = json.load(f)
        print(f"Loaded {len(self.documents)} documents from knowledge base.")

    def search(self, query: str, k: int = 3) -> List[Dict[str, str]]:
        """
        Simple retrieval: Find documents where keywords from query appear most frequently.
        """
        if not self.documents:
            return []

        query_words = set(query.lower().split())
        
        scored_docs = []
        for doc in self.documents:
            score = 0
            # Search in title and content
            text = (doc.get("title", "") + " " + doc.get("content", "")).lower()
            
            for word in query_words:
                if len(word) > 3 and word in text:
                    score += 1
            
            if score > 0:
                scored_docs.append((score, doc))
        
        # Sort by score desc
        scored_docs.sort(key=lambda x: x[0], reverse=True)
        
        # Return top k results
        return [doc for score, doc in scored_docs[:k]]

# Singleton instance
# Resolves to backend/data/knowledge_base.json
# File is at backend/app/services/rag.py
# .parent -> services
# .parent -> app
# .parent -> backend
KNOWLEDGE_BASE_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "knowledge_base.json"
kb = KnowledgeBase(KNOWLEDGE_BASE_PATH)

def retrieve_context(query: str) -> str:
    results = kb.search(query, k=3)
    if not results:
        return ""
    
    context_str = "Relevant Medical Knowledge:\n"
    for i, doc in enumerate(results):
        context_str += f"--- Source {i+1} ---\n{doc['content']}\n\n"
    
    return context_str
