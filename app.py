from flask import Flask, render_template, request, jsonify
from config import Config
from core.rag import RAGEngine
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config.from_object(Config)

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

rag = RAGEngine()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/ask', methods=['POST'])
def ask():
    data = request.json
    query = data.get('query')
    if not query:
        return jsonify({"error": "No query provided"}), 400
    
    result = rag.ask(query)
    return jsonify(result)

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({"error": "No file part"}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No selected file"}), 400
    
    if file:
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # Ingest
        num_chunks = rag.ingest_file(filepath)
        return jsonify({"message": f"File uploaded and indexed. {num_chunks} chunks created."})

@app.route('/correct', methods=['POST'])
def correct():
    data = request.json
    query = data.get('query')
    correction = data.get('correction')
    
    if not query or not correction:
        return jsonify({"error": "Missing query or correction"}), 400
        
    rag.save_feedback(query, correction)
    return jsonify({"message": "Feedback saved. The system will learn from this."})

@app.route('/vote', methods=['POST'])
def vote():
    data = request.json
    doc_id = data.get('doc_id')
    vote_type = data.get('vote') # 'up' or 'down'
    
    if not doc_id or vote_type not in ['up', 'down']:
        return jsonify({"error": "Invalid vote data"}), 400
        
    new_score = rag.vote_document(doc_id, vote_type)
    return jsonify({"message": "Vote recorded", "new_score": new_score})



@app.route('/clear', methods=['POST'])
def clear_chat():
    rag.clear_history()
    return jsonify({"message": "Chat history cleared"})

@app.route('/reset', methods=['POST'])
def reset_db():
    rag.reset_knowledge_base()
    return jsonify({"message": "Knowledge Base and Chat History have been reset."})

if __name__ == '__main__':
    app.run(debug=True, port=5000)
