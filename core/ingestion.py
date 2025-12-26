import fitz  # PyMuPDF
import os

def process_pdf(file_path):
    """
    Reads a PDF and returns a list of text chunks.
    """
    try:
        doc = fitz.open(file_path)
        text = ""
        for page in doc:
            text += page.get_text() + "\n"
        
        return chunk_text(text)
    except Exception as e:
        print(f"Error processing PDF {file_path}: {e}")
        return []

def chunk_text(text, chunk_size=1000, overlap=200):
    chunks = []
    start = 0
    text_len = len(text)
    
    while start < text_len:
        end = min(start + chunk_size, text_len)
        chunk = text[start:end]
        chunks.append(chunk)
        start += (chunk_size - overlap)
        
    return chunks
