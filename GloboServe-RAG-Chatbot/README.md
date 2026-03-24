# GloboServe Support Assistant 🤖

The **GloboServe Support Assistant** is a full-stack, RAG (Retrieval-Augmented Generation) based chatbot designed to provide intelligent support. It leverages **Google's Gemini LLM** for natural language generation and **ChromaDB Cloud** as a vector store for retrieving relevant context.

---

## 🚀 Features

- **RAG-Powered Conversations**: Retrieves relevant information from a knowledge base to provide context-aware answers.
- **Voice-to-Text**: Integration with the Web Speech API for hands-free queries.
- **Modern UI**: A responsive and polished chat interface built with Vue.js 3.
- **Quick Topics**: Suggested queries to help users get started quickly.
- **Local Embeddings**: Uses `BAAI/bge-small-en-v1.5` for efficient local embedding generation.

---

## 🏗️ Architecture

- **Frontend**: Single-page application using **Vue.js 3** and **Vanilla CSS**.
- **Backend**: **Flask** API (Python 3.12) orchestrating retrieval and generation.
- **Vector Store**: **ChromaDB Cloud** (via `langchain-chroma`).
- **LLM**: **Google Gemini** (via `google-genai`).
- **Embeddings**: **HuggingFace** (`BAAI/bge-small-en-v1.5`).

---

## 🛠️ Setup & Installation

### 1. Prerequisites
- **Python 3.12+**
- A **Gemini API Key** (from Google AI Studio).
- **ChromaDB Cloud** credentials (Tenant, Database, and API Key).

### 2. Backend Setup
1. Navigate to the `backend/` directory:
   ```bash
   cd backend
   ```
2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Configure your environment variables in a `.env` file:
   ```env
   CHROMA_API_KEY=your_chroma_api_key
   CHROMA_TENANT=your_tenant_id
   CHROMA_DATABASE=your_database_name
   GEMINI_API_KEY=your_gemini_api_key
   ```
5. Run the backend server:
   ```bash
   python app.py
   ```
   The server will start on `http://localhost:8000`.

### 3. Frontend Setup
1. Navigate to the `frontend/` directory:
   ```bash
   cd frontend
   ```
2. Open `index.html` in any modern web browser.
   - *Note: Ensure the backend is running so the frontend can communicate with the `/ask` endpoint.*

---

## 📖 How it Works

1. **User Query**: The user sends a message via the text input or voice button.
2. **Context Retrieval**: The backend performs a similarity search in **ChromaDB** using the query's embedding.
3. **Augmentation**: The retrieved context is combined with the user's query into a prompt.
4. **Generation**: **Gemini LLM** generates a helpful response based on the provided context.
5. **Display**: The response is streamed back to the frontend and displayed to the user.

---

## 📂 Project Structure

```text
.
├── backend/
│   ├── app.py           # Flask application & RAG logic
│   ├── .env             # Configuration (API keys)
│   └── api.rest         # Sample API tests
└── frontend/
    ├── index.html       # Vue.js application structure
    ├── script.js        # Frontend logic & API calls
    └── style.css        # UI styling & animations
```


