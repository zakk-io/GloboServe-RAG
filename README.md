# 🌐 GloboServe RAG Ecosystem

![LLM](https://img.shields.io/badge/LLM-Google%20Gemini-orange)
![VectorDB](https://img.shields.io/badge/VectorDB-ChromaDB-purple)
![AWS](https://img.shields.io/badge/Cloud-AWS-yellow)

> 🚀 A modular **Retrieval-Augmented Generation (RAG)** platform for building intelligent, context-aware support systems with multi-channel delivery (Web + Telegram).

---

## 📌 Overview

The **GloboServe RAG Ecosystem** is composed of three interconnected services:

| Component                     | Role                                |
| ----------------------------- | ----------------------------------- |
| 🧠 `GloboServe-RAG-knowledge` | Data ingestion & embedding pipeline |
| 🤖 `GloboServe-RAG-Chatbot`   | Core RAG engine (LLM + API + UI)    |
| 📩 `GloboServe-RAG-Telegram`  | Telegram bot integration            |

---

## 🏗️ Architecture Diagram

```mermaid
flowchart TD
    A[AWS S3 Documents] --> B[Knowledge Pipeline]
    B --> C[ChromaDB Cloud]

    C --> D[RAG Backend API]
    D --> E[Vue.js Frontend]
    D --> F[Telegram Adapter]

    F --> G[Telegram Users]
    E --> H[Web Users]
```

---



## 📦 Projects Breakdown



### 🧠 GloboServe-RAG-knowledge

> 📚 Knowledge ingestion and vectorization pipeline

**Key Features:**

* AWS S3 document ingestion
* Smart chunking strategies (semantic, regex, recursive)
* Embedding generation (`BAAI/bge-small-en-v1.5`)
* Real-time sync via SQS events
* Deduplication using MD5 hashing

**Modes:**

* `main.py` → Full batch ingestion
* `worker.py` → Real-time incremental updates

---

### 🤖 GloboServe-RAG-Chatbot

> 🧠 Core RAG engine + UI

**Stack:**

* Backend: Flask API (`/ask`)
* LLM: Google Gemini
* Vector DB: ChromaDB Cloud
* Frontend: Vue.js

**Features:**

* Context-aware responses
* Voice-to-text input
* Suggested prompts
* Real-time interaction

---

### 📩 GloboServe-RAG-Telegram

> 🔗 Telegram integration layer

**Functionality:**

* Webhook listener (Flask)
* Forwards user queries to RAG backend
* Sends responses back to Telegram users

**Flow:**

* Telegram → Webhook → RAG API → Response → Telegram

---


## 🚀 Quick Start

### 1️⃣ Start Knowledge Pipeline

```bash
cd GloboServe-RAG-knowledge
python main.py      # Initial ingestion
python worker.py    # Real-time sync
```

---

### 2️⃣ Start RAG Backend

```bash
cd GloboServe-RAG-Chatbot/backend
python app.py
```

📍 Runs on: `http://localhost:8000`

---

### 3️⃣ Launch Frontend

```bash
cd GloboServe-RAG-Chatbot/frontend
open index.html
```

---

### 4️⃣ Start Telegram Adapter

```bash
cd GloboServe-RAG-Telegram
python app.py
```

Set webhook:

```bash
curl -X POST "https://api.telegram.org/bot<TOKEN>/setWebhook" \
-d '{"url":"<PUBLIC_URL>/webhook"}'
```

---

## 🧰 Tech Stack

| Layer        | Technology                           |
| ------------ | ------------------------------------ |
| LLM          | Google Gemini                        |
| Embeddings   | HuggingFace (BAAI/bge-small-en-v1.5) |
| Vector Store | ChromaDB Cloud                       |
| Backend      | Flask                                |
| Frontend     | Vue.js                               |
| Messaging    | Telegram Bot API                     |
| Storage      | AWS S3                               |
| Queue        | AWS SQS                              |

---


## 📁 Repository Structure

```bash
.
├── GloboServe-RAG-knowledge/
├── GloboServe-RAG-Chatbot/
│   ├── backend/
│   └── frontend/
└── GloboServe-RAG-Telegram/
```

---
