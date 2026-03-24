import boto3
import json
import os
import re
import time
import hashlib
import logging
from urllib.parse import unquote_plus
from dotenv import load_dotenv

from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_experimental.text_splitter import SemanticChunker
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
import chromadb

# -------- LOGGING --------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger(__name__)

load_dotenv()

# -------- AWS CLIENTS --------
s3 = boto3.client("s3", region_name="eu-north-1")
sqs = boto3.client("sqs", region_name="eu-north-1")

QUEUE_URL = os.getenv(
    "SQS_QUEUE_URL",
    "https://sqs.eu-north-1.amazonaws.com/152569707942/GloboServe-RAG-s3-processing-queue"
)

# -------- EMBEDDINGS --------
embeddings = HuggingFaceEmbeddings(
    model_name="BAAI/bge-small-en-v1.5",
    model_kwargs={"device": "cpu"},
    encode_kwargs={"normalize_embeddings": True}
)

# -------- CHROMA --------
client = chromadb.CloudClient(
    api_key=os.getenv("CHROMA_API_KEY"),
    tenant=os.getenv("CHROMA_TENANT"),
    database=os.getenv("CHROMA_DATABASE"),
)

collection = Chroma(
    client=client,
    collection_name="knowledge",
    embedding_function=embeddings,
)

# -------- HELPERS --------
def download_file(bucket: str, key: str) -> str:
    """Download file from S3 to /tmp and return local path."""
    local_path = f"/tmp/{key.split('/')[-1]}"
    logger.info(f"⬇️  Downloading s3://{bucket}/{key} → {local_path}")
    s3.download_file(bucket, key, local_path)
    return local_path


def load_document(path: str):
    """Load document from local path."""
    loader = TextLoader(path)
    return loader.load()


def make_chunk_id(doc: Document) -> str:
    """Generate a deterministic MD5 chunk ID from source + content prefix."""
    base = doc.metadata.get("source", "") + doc.page_content[:100]
    return hashlib.md5(base.encode()).hexdigest()


def cleanup_tmp(local_path: str):
    """Remove temp file from /tmp to avoid disk exhaustion."""
    try:
        if os.path.exists(local_path):
            os.remove(local_path)
            logger.info(f"🧹 Cleaned up temp file: {local_path}")
    except Exception as e:
        logger.warning(f"⚠️  Could not remove temp file {local_path}: {e}")


# -------- CHUNKING --------
def chunk_manual(docs: list[Document]) -> list[Document]:
    """Recursive character splitting for manual documents."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=180,
    )
    return splitter.split_documents(docs)


def chunk_policy(docs: list[Document]) -> list[Document]:
    """Semantic chunking for policy documents."""
    splitter = SemanticChunker(
        embeddings=embeddings,
        breakpoint_threshold_type="percentile",
        breakpoint_threshold_amount=90
    )
    return splitter.split_documents(docs)


def chunk_help_center(docs: list[Document], key: str) -> list[Document]:
    """
    Custom regex-based chunking for help center articles.
    Inherits caller metadata and appends article_title.
    """
    chunks = []

    for doc in docs:
        content = doc.page_content

        raw_articles = re.split(r'\n\n(?=[A-Z][^\n]{5,80}\?\n\n)', content)

        for article in raw_articles:
            article = article.strip()
            if not article:
                continue

            title = article.splitlines()[0]

            # FIX: inherit full caller metadata (includes source, knowledge_type, etc.)
            chunks.append(Document(
                page_content=article,
                metadata={
                    **doc.metadata,          # inherit all existing metadata
                    "article_title": title,  # then append article-specific field
                }
            ))

    return chunks


# -------- DELETE --------
def delete_file_chunks(key: str):
    """Remove all Chroma chunks associated with a given S3 key."""
    logger.info(f"🗑️  Deleting all chunks for source: {key}")
    collection.delete(where={"source": key})


# -------- PROCESS FILE --------
def process_file(bucket: str, key: str):
    """
    Full pipeline for a new or updated file:
      1. Delete old chunks (handles updates cleanly)
      2. Download from S3
      3. Chunk based on path prefix
      4. Embed and store in Chroma
    """
    logger.info(f"📥 Processing: s3://{bucket}/{key}")

    # Skip unsupported file types early
    if not key.endswith((".txt", ".md")):
        logger.warning(f"⚠️  Unsupported file type, skipping: {key}")
        return

    # Delete stale chunks before re-indexing (handles both new + update cases)
    delete_file_chunks(key)

    local_file = download_file(bucket, key)

    try:
        documents = load_document(local_file)
        chunks = []

        for doc in documents:
            # Stamp source on every doc before chunking
            doc.metadata["source"] = key

            source = key.lower()

            if "knowledge/policy/" in source:
                doc.metadata["knowledge_type"] = "policy"
                new_chunks = chunk_policy([doc])

            elif "knowledge/help_center/" in source:
                doc.metadata["knowledge_type"] = "help"
                new_chunks = chunk_help_center([doc], key)

            elif "knowledge/manual/" in source:
                doc.metadata["knowledge_type"] = "manual"
                new_chunks = chunk_manual([doc])

            else:
                logger.warning(f"⚠️  Unknown path prefix, skipping doc in: {key}")
                continue

            # Ensure source is preserved after chunking (some splitters drop metadata)
            for chunk in new_chunks:
                chunk.metadata["source"] = key

            chunks.extend(new_chunks)

        if not chunks:
            logger.warning(f"⚠️  No chunks produced for: {key}")
            # Raise so SQS message is NOT deleted → allows manual investigation
            raise ValueError(f"No chunks created for {key}. Check file content and path prefix.")

        ids = [make_chunk_id(c) for c in chunks]

        # Batch insert into Chroma
        batch_size = 20
        total_batches = (len(chunks) + batch_size - 1) // batch_size

        for i in range(0, len(chunks), batch_size):
            batch_chunks = chunks[i:i + batch_size]
            batch_ids = ids[i:i + batch_size]
            collection.add_documents(batch_chunks, ids=batch_ids)
            logger.info(f"✅ Uploaded batch {i // batch_size + 1}/{total_batches}")

        logger.info(f"🎉 Done: {len(chunks)} chunks indexed for {key}")

    finally:
        # Always clean up /tmp regardless of success or failure
        cleanup_tmp(local_file)


# -------- EXTEND VISIBILITY TIMEOUT --------
def extend_visibility(receipt_handle: str, timeout: int = 60):
    """
    Extend SQS message visibility to prevent re-delivery during long processing.
    Call this before operations that may take >30s (default visibility timeout).
    """
    try:
        sqs.change_message_visibility(
            QueueUrl=QUEUE_URL,
            ReceiptHandle=receipt_handle,
            VisibilityTimeout=timeout
        )
    except Exception as e:
        logger.warning(f"⚠️  Could not extend visibility timeout: {e}")


# -------- MAIN LOOP --------
logger.info("🚀 Worker started, polling SQS...")

EMPTY_POLL_BACKOFF = 2  # seconds to sleep when queue is empty

while True:
    response = sqs.receive_message(
        QueueUrl=QUEUE_URL,
        MaxNumberOfMessages=1,
        WaitTimeSeconds=20  # long polling — avoids busy-waiting
    )

    messages = response.get("Messages", [])

    # Back off slightly when queue is empty to reduce CPU spin
    if not messages:
        time.sleep(EMPTY_POLL_BACKOFF)
        continue

    for msg in messages:
        receipt_handle = msg["ReceiptHandle"]
        body = json.loads(msg["Body"])

        # FIX: Guard against S3 test events (sent on first SQS/S3 wiring)
        if "Records" not in body:
            logger.info("ℹ️  Skipping non-record SQS message (e.g. S3 test event)")
            sqs.delete_message(QueueUrl=QUEUE_URL, ReceiptHandle=receipt_handle)
            continue

        record = body["Records"][0]
        event_name = record["eventName"]

        # FIX: URL-decode key to handle spaces and special characters
        bucket = record["s3"]["bucket"]["name"]
        key = unquote_plus(record["s3"]["object"]["key"])

        logger.info(f"📨 Event: {event_name} | Key: {key}")

        try:
            if event_name.startswith("ObjectCreated"):
                # Extend visibility before potentially slow processing
                extend_visibility(receipt_handle, timeout=120)
                process_file(bucket, key)

            elif event_name.startswith("ObjectRemoved"):
                delete_file_chunks(key)

            else:
                logger.warning(f"⚠️  Unhandled event type: {event_name}")

            # Only delete from SQS after successful processing
            sqs.delete_message(QueueUrl=QUEUE_URL, ReceiptHandle=receipt_handle)
            logger.info(f"🗂️  SQS message deleted for: {key}")

        except Exception as e:
            # Do NOT delete the message → SQS will redeliver after visibility timeout
            logger.error(f"❌ Error processing {key}: {e}", exc_info=True)