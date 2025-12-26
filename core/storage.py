import chromadb
import google.generativeai as genai
from config import Config
import datetime

class GeminiEmbeddingFunction(chromadb.EmbeddingFunction):
    def __call__(self, input: list[str]) -> list[list[float]]:
        if not Config.GOOGLE_API_KEY:
            # Return dummy embeddings if key is missing to prevent crash during init
            return [[0.0] * 768 for _ in input]
        
        try:
            # Batch embedding
            result = genai.embed_content(
                model=Config.EMBEDDING_MODEL,
                content=input,
                task_type="retrieval_query"
            )
            # Check if result is a list (single input) or dict (batch)
            if 'embedding' in result:
                return result['embedding']
            return []
        except Exception as e:
            print(f"Embedding error: {e}")
            return [[0.0] * 768 for _ in input]

class VectorDB:
    def __init__(self):
        self.client = chromadb.PersistentClient(path=Config.CHROMA_DB_DIR)
        self.embedding_fn = GeminiEmbeddingFunction()
        
        self.docs_col = self.client.get_or_create_collection(
            name="documents",
            embedding_function=self.embedding_fn,
            metadata={"hnsw:space": "cosine"}
        )
        
        self.feedback_col = self.client.get_or_create_collection(
            name="feedback",
            embedding_function=self.embedding_fn,
            metadata={"hnsw:space": "cosine"}
        )

    def add_documents(self, documents, metadatas, ids):
        # Ensure metadatas have a 'score' field
        for m in metadatas:
            if 'score' not in m:
                m['score'] = 1.0
        
        self.docs_col.add(
            documents=documents,
            metadatas=metadatas,
            ids=ids
        )

    def add_feedback(self, query, correction):
        # Store feedback as a 'document' where the content is the correction
        # But we embed the QUERY so that when the same query comes up, we find this correction.
        # Wait, if we embed the query, we find it when the user asks the same question.
        # If we embed the correction, we find it when the user asks something semantically similar to the correction.
        # The user requirement: "when the user provides corrections... use it in future responses."
        # Strategy: Embed the QUERY. When a similar query is asked, we retrieve the correction.
        # ALSO: Embed the CORRECTION? 
        # Let's stick to embedding the Query for now, as it maps "Question -> Correct Answer".
        
        timestamp = datetime.datetime.now().isoformat()
        self.feedback_col.add(
            documents=[correction], # We store the correction text
            metadatas=[{"original_query": query, "timestamp": timestamp, "type": "correction", "score": 5.0}], # High initial score
            ids=[f"feedback_{timestamp}"]
        )
        
        # Also, we might want to find the original document that was wrong and downvote it?
        # That requires knowing which doc was used. We can do that in the upper layer.

    def query_documents(self, query, n_results=5):
        return self.docs_col.query(
            query_texts=[query],
            n_results=n_results
        )

    def query_feedback(self, query, n_results=2):
        return self.feedback_col.query(
            query_texts=[query],
            n_results=n_results
        )

    def update_document_score(self, doc_id, delta):
        # Chroma doesn't support partial metadata update easily in all versions, 
        # but we can get, update, and upsert.
        data = self.docs_col.get(ids=[doc_id], include=['metadatas', 'documents', 'embeddings'])
        if data['ids']:
            meta = data['metadatas'][0]
            current_score = meta.get('score', 1.0)
            new_score = max(0.1, current_score + delta) # Prevent negative or zero
            meta['score'] = new_score
            
            self.docs_col.update(
                ids=[doc_id],
                metadatas=[meta]
            )
            return new_score
        return None

    def clear_database(self):
        try:
            self.client.delete_collection("documents")
            self.client.delete_collection("feedback")
            
            # Re-create
            self.docs_col = self.client.get_or_create_collection(
                name="documents",
                embedding_function=self.embedding_fn,
                metadata={"hnsw:space": "cosine"}
            )
            self.feedback_col = self.client.get_or_create_collection(
                name="feedback",
                embedding_function=self.embedding_fn,
                metadata={"hnsw:space": "cosine"}
            )
            return True
        except Exception as e:
            print(f"Error clearing DB: {e}")
            return False
