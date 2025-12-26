import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
    CHROMA_DB_DIR = os.path.join(os.getcwd(), "db")
    UPLOAD_FOLDER = os.path.join(os.getcwd(), "uploads")
    EMBEDDING_MODEL = "models/text-embedding-004"
    LLM_MODEL = "gemini-flash-latest"
    
    # Self-Improvement Settings
    FEEDBACK_WEIGHT = 2.0  # Multiplier for feedback relevance
    MIN_CONFIDENCE = 0.7
