# GloboServe-RAG-knowledge

This project is the knowledge ingestion pipeline for the GloboServe RAG system. It is responsible for fetching documents from AWS S3, processing them using specialized chunking strategies, generating embeddings, and synchronizing them with a ChromaDB Cloud instance.

## Architecture

The pipeline supports two modes of operation:

1.  **Batch Ingestion (`main.py`)**: A script that performs a full scan of the `aws-s3-streamlit` bucket using `S3DirectoryLoader` and uploads all documents to ChromaDB. Ideal for initial setup or full re-indexing.
2.  **Real-time Worker (`worker.py`)**: An event-driven worker that polls an AWS SQS queue for S3 events (`ObjectCreated`, `ObjectRemoved`). It enables near-instant synchronization of the vector store as files are added, modified, or deleted in S3.

## How It Works

### 1. Data Loading
- **Batch**: Uses `S3DirectoryLoader` to fetch the entire document tree.
- **Worker**: Listens for SQS messages triggered by S3 events, downloads specific files using `boto3`, and handles cleanup of local temporary files.

### 2. Smart Chunking
Depending on the file path in S3, it applies different splitting strategies:
- **`/knowledge/policy/`**: Uses `SemanticChunker` to split text based on semantic meaning (90th percentile threshold).
- **`/knowledge/help_center/`**: Uses a custom regex-based splitter designed for FAQ-style articles, preserving the article title in metadata.
- **`/knowledge/manual/`**: Uses `RecursiveCharacterTextSplitter` (chunk size 500, overlap 180) for standard documentation.

### 3. Embedding Generation
It uses the `BAAI/bge-small-en-v1.5` model (via Hugging Face) to create high-quality vector representations. The model runs on CPU with normalized embeddings for optimal cosine similarity search.

### 4. Vector Storage & Deduplication
- **Storage**: Chunks are stored in a ChromaDB Cloud collection named `knowledge`.
- **Deduplication**: The worker generates deterministic MD5 IDs based on the source path and content prefix.
- **Updates/Deletions**: The worker automatically removes stale chunks before re-indexing an updated file and handles `ObjectRemoved` events to keep the vector store in sync with S3.

## Setup Instructions

### 1. Prerequisites
- Python 3.12+
- Access to AWS S3 and SQS (with appropriate permissions)
- A ChromaDB Cloud account

### 2. Installation
Clone the repository and install dependencies:

```bash
# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install requirements
pip install -r requirements.txt
```

### 3. Environment Configuration
Create a `.env` file in the root directory:

```ini
# AWS Credentials
aws_access_key_id=your_aws_access_key
aws_secret_access_key=your_aws_secret_key
SQS_QUEUE_URL=your_sqs_queue_url

# ChromaDB Cloud Credentials
CHROMA_API_KEY=your_chroma_api_key
CHROMA_TENANT=your_chroma_tenant_name
CHROMA_DATABASE=your_chroma_database_name
```

## Usage

### Run Batch Ingestion
To perform a full sync of the S3 bucket:
```bash
python main.py
```

### Run Real-time Worker
To start the continuous polling worker:
```bash
python worker.py
```
