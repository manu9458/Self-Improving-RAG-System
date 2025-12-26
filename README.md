# Self-Improving RAG System

A production-ready RAG system with a self-improvement loop, built with Flask, ChromaDB, and Google Gemini.

## Features

-   **Self-Improving Memory**: The system learns from user corrections. Feedback is stored in a vector database and retrieved to override or augment future answers.
-   **Ranking Optimizer**: Documents are re-ranked based on user votes (thumbs up/down) and feedback relevance.
-   **Gemini Powered**: Uses Google's Gemini 1.5 Flash for fast, accurate generation and Gemini Embeddings for retrieval.
-   **Modern UI**: A premium, dark-mode interface with glassmorphism effects.
-   **PDF Ingestion**: Drag-and-drop PDF upload for dynamic knowledge base expansion.

## Setup

1.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

2.  **Configure Environment**:
    -   Rename `.env.example` to `.env`.
    -   Add your Google Gemini API Key:
        ```
        GOOGLE_API_KEY=your_key_here
        ```

3.  **Run the Application**:
    ```bash
    python app.py
    ```
    Access the app at `http://localhost:5000`.

## How it Works

1.  **Ask**: Query the system. It retrieves chunks from uploaded PDFs and any relevant user feedback.
2.  **Vote**: Click thumbs up/down on sources. This adjusts the "score" of the document chunk, affecting its future ranking.
3.  **Correct**: If an answer is wrong, click "Report Issue / Provide Correction". The system saves this feedback. Next time a similar question is asked, this feedback is retrieved with high priority.
