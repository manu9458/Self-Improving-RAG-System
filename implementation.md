# Implementation Details

## System Architecture

CogniVault is designed as a modular, self-improving RAG system.

### 1. Core Components

*   **Flask Backend**: Serves the web UI and exposes API endpoints for RAG operations.
*   **ChromaDB**: A local vector database used to store:
    *   **Documents**: Chunked PDF content with embeddings.
    *   **Feedback**: User corrections with embeddings of the original query.
*   **Gemini API**:
    *   **Embeddings**: `models/text-embedding-004` is used to convert text to vectors.
    *   **Generation**: `gemini-1.5-flash-001` is used for answer generation and question creation.

### 2. Self-Improvement Mechanism

The system implements a "human-in-the-loop" reinforcement learning strategy:

1.  **Feedback Storage**: When a user corrects an answer, the correction is stored in a separate `feedback` collection in ChromaDB.
2.  **Retrieval Augmentation**:
    *   When a new query arrives, the system searches BOTH the `documents` and `feedback` collections.
    *   Feedback matches are given a significantly higher score/weight.
3.  **Context Construction**: The prompt sent to the LLM explicitly instructs it to prioritize `[USER CORRECTION]` content over other sources.

### 3. Ranking Optimizer

A lightweight ranking algorithm is applied to search results:

*   Each document chunk has a `score` metadata field (default 1.0).
*   **Voting**: User thumbs-up/down actions increment or decrement this score.
*   **Re-ranking**: During retrieval, the vector distance (similarity) is adjusted by the score: `adjusted_dist = dist / (score ** 0.5)`. Higher scores effectively "pull" the document closer, making it more likely to be selected as top context.

### 4. Conversation History

The system maintains a short-term memory of the conversation:
1.  **History Tracking**: The last 3 turns (User Query + Bot Answer) are stored in memory.
2.  **Contextual Generation**: This history is appended to the prompt, allowing the LLM to understand follow-up questions (e.g., "What does that mean?").
3.  **Clear Chat**: A "Clear Chat" button allows the user to reset this history and start fresh.

## Directory Structure

*   `app.py`: Main application entry point.
*   `config.py`: Configuration settings.
*   `core/`:
    *   `rag.py`: Main RAG logic (retrieval, generation, feedback).
    *   `storage.py`: Database interactions.
    *   `ingestion.py`: PDF processing.
*   `static/`: CSS and JS assets.
*   `templates/`: HTML templates.
