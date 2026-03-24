from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import S3DirectoryLoader
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_experimental.text_splitter import SemanticChunker
from langchain_core.documents import Document
from langchain_chroma import Chroma
import chromadb
import os
import re
from dotenv import load_dotenv

load_dotenv()

# Load knowledge from S3
loader = S3DirectoryLoader(
    "aws-s3-streamlit",
    aws_access_key_id=os.getenv("aws_access_key_id"),
    aws_secret_access_key=os.getenv("aws_secret_access_key"),
)
documents = loader.load()


embeddings = HuggingFaceEmbeddings(
    model_name="BAAI/bge-small-en-v1.5",
    model_kwargs={"device": "cpu"},
    encode_kwargs={"normalize_embeddings": True}
)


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



def chunk_manual(docs):
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=180,
        length_function=len,
        is_separator_regex=False,
    )
    return text_splitter.split_documents(docs) 


def chunk_policy(docs):
    text_splitter = SemanticChunker(
        embeddings=embeddings,
        breakpoint_threshold_type="percentile",
        breakpoint_threshold_amount=90
    )
    return text_splitter.split_documents(docs) 


def chunk_help_center(docs):
    """
    Handles S3DirectoryLoader output where ## and --- are stripped.
    Format after loading: 'Title?\n\nBody text\n\nNext Title?\n\nBody...'
    Split on double newline followed by a title-like line (short line ending in ?)
    """
    chunks = []

    for doc in docs:
        content = doc.page_content

        # Split on \n\n that is followed by a new article title
        # Titles are short lines ending with '?' (questions)
        raw_articles = re.split(r'\n\n(?=[A-Z][^\n]{5,80}\?\n\n)', content)

        for article in raw_articles:
            article = article.strip()
            if not article:
                continue

            # First line is the title (## was stripped by S3 loader)
            lines = article.splitlines()
            title = lines[0].strip() if lines else ""

            chunks.append(Document(
                page_content=article,
                metadata={
                    **doc.metadata,
                    "article_title": title,
                }
            ))

    return chunks


chunks = []

for doc in documents:
    source = doc.metadata.get("source", "").lower()

    if "knowledge/policy/" in source:
        doc.metadata["knowledge_type"] = "policy"
        doc.metadata["access_type"] = "public"
        new_chunks = chunk_policy([doc])
        chunks.extend(new_chunks)
        print(f"chunk_policy: {len(new_chunks)} chunks created from {source}")  

    elif "knowledge/help_center/" in source:
        doc.metadata["knowledge_type"] = "help"
        doc.metadata["access_type"] = "public"
        new_chunks = chunk_help_center([doc])
        chunks.extend(new_chunks)
        print(f"chunk_help_center: {len(new_chunks)} chunks created from {source}")      
                

    elif "knowledge/manual/" in source:
        doc.metadata["knowledge_type"] = "manual"
        doc.metadata["access_type"] = "private"
        new_chunks = chunk_manual([doc])
        chunks.extend(new_chunks)
        print(f"chunk_manual: {len(new_chunks)} chunks created from {source}")  
        



def add_in_batches(collection, chunks, batch_size=20):
    for i in range(0, len(chunks), batch_size):
        batch_chunks = chunks[i:i+batch_size]
        collection.add_documents(batch_chunks)
        print(f"✅ Uploaded batch {i//batch_size + 1} ({len(batch_chunks)} chunks)")


add_in_batches(collection, chunks, batch_size=20)



