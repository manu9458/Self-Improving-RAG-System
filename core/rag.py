import google.generativeai as genai
from config import Config
from core.storage import VectorDB
from core.ingestion import process_pdf
import os
import uuid

class RAGEngine:
    def __init__(self):
        self.db = VectorDB()
        self.history = [] # Store conversation history
        if Config.GOOGLE_API_KEY:
            genai.configure(api_key=Config.GOOGLE_API_KEY)
            self.model = genai.GenerativeModel(Config.LLM_MODEL)
        else:
            self.model = None

    def ingest_file(self, file_path):
        chunks = process_pdf(file_path)
        if not chunks:
            return 0
        
        filename = os.path.basename(file_path)
        ids = [str(uuid.uuid4()) for _ in chunks]
        metadatas = [{"source": filename, "chunk_index": i, "score": 1.0} for i in range(len(chunks))]
        
        self.db.add_documents(chunks, metadatas, ids)
        return len(chunks)

    def ask(self, query):
        if not self.model:
            return {"answer": "Error: Google API Key is missing. Please configure it in .env.", "sources": []}

        # 1. Retrieve Docs
        docs_result = self.db.query_documents(query, n_results=10)
        
        # 2. Retrieve Feedback
        feedback_result = self.db.query_feedback(query, n_results=3)
        
        # 3. Process & Re-rank
        candidates = []
        
        # Process Docs
        if docs_result and docs_result['ids']:
            for i in range(len(docs_result['ids'][0])):
                doc_id = docs_result['ids'][0][i]
                dist = docs_result['distances'][0][i]
                meta = docs_result['metadatas'][0][i]
                content = docs_result['documents'][0][i]
                score = meta.get('score', 1.0)
                
                # Re-ranking: Lower distance is better. Higher score is better.
                # We divide distance by score factor.
                adjusted_dist = dist / (score ** 0.5)
                
                candidates.append({
                    "id": doc_id,
                    "content": content,
                    "source": meta.get('source', 'unknown'),
                    "score": score,
                    "raw_dist": dist,
                    "adjusted_dist": adjusted_dist,
                    "type": "document"
                })

        # Process Feedback
        if feedback_result and feedback_result['ids']:
             for i in range(len(feedback_result['ids'][0])):
                content = feedback_result['documents'][0][i]
                dist = feedback_result['distances'][0][i]
                meta = feedback_result['metadatas'][0][i]
                
                # Boost feedback relevance
                candidates.append({
                    "id": feedback_result['ids'][0][i],
                    "content": f"[USER CORRECTION]: {content}",
                    "source": "User Feedback",
                    "score": 10.0, 
                    "raw_dist": dist,
                    "adjusted_dist": dist / 5.0, # Significant boost
                    "type": "feedback"
                })

        # Sort by adjusted distance (ascending)
        candidates.sort(key=lambda x: x['adjusted_dist'])
        
        # Take top 5
        top_k = candidates[:5]
        
        # Construct Context
        context_text = ""
        sources = []
        seen_sources = set()
        
        for item in top_k:
            context_text += f"Source: {item['source']}\nContent: {item['content']}\n\n"
            if item['id'] not in seen_sources:
                sources.append({"source": item['source'], "id": item['id'], "score": item['score'], "type": item['type']})
                seen_sources.add(item['id'])
        
        # Format history
        history_text = ""
        for h in self.history[-3:]: # Keep last 3 turns
            history_text += f"User: {h['user']}\nAssistant: {h['bot']}\n"

        prompt = f"""You are a helpful and accurate assistant. Answer the question using ONLY the provided context and conversation history.
        If the context contains [USER CORRECTION], treat it as the absolute truth, overriding other sources if they conflict.
        Cite your sources by referring to the Source Name.
        
        Context:
        {context_text}
        
        Conversation History:
        {history_text}
        
        Question: {query}
        
        Answer:"""
        
        try:
            response = self.model.generate_content(prompt)
            answer = response.text
            
            # Update history
            self.history.append({"user": query, "bot": answer})
            
            return {"answer": answer, "sources": sources}
        except Exception as e:
            return {"answer": f"Error generating response: {e}", "sources": sources}

    def save_feedback(self, query, correction):
        self.db.add_feedback(query, correction)
        return True
    
    def vote_document(self, doc_id, vote_type):
        # vote_type: 'up' or 'down'
        delta = 0.5 if vote_type == 'up' else -0.5
        new_score = self.db.update_document_score(doc_id, delta)
        return new_score
    
    def clear_history(self):
        self.history = []
        return True

    def reset_knowledge_base(self):
        self.clear_history()
        return self.db.clear_database()
