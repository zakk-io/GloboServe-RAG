from flask import Flask, request, jsonify
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from google import genai
import chromadb, os
from dotenv import load_dotenv
from flask_cors import CORS

load_dotenv()

app = Flask(__name__)
CORS(app)

embeddings = HuggingFaceEmbeddings(
    model_name="BAAI/bge-small-en-v1.5",
    model_kwargs={"device": "cpu"},
    encode_kwargs={"normalize_embeddings": True}
)

collection = Chroma(
    client=chromadb.CloudClient(
        api_key=os.getenv("CHROMA_API_KEY"),
        tenant=os.getenv("CHROMA_TENANT"),
        database=os.getenv("CHROMA_DATABASE"),
    ),
    collection_name="knowledge",
    embedding_function=embeddings,
)


def get_relevant_chunks(query: str, k: int = 5):
    results = collection.similarity_search_with_score(
        query=query,
        k=k,
        filter={"access_type": "public"}
    )

    relevant_chunks = []
    for doc, distance in results:
        if distance <= 0.7:
            relevant_chunks.append(doc)
            
    print(f"Found {len(relevant_chunks)} relevant chunks for query: '{query}'")  

    return relevant_chunks


def generate_answer(chunks: list, user_query: str):
    context = "\n\n".join([chunk.page_content for chunk in chunks])

    prompt = f"""
    You are a helpful assistant for a SaaS Customer Support Platform.
    Answer ONLY using the context below.
    If you don't know, say: I don't know.

    User query: {user_query}

    Context: {context}
    """
    client = genai.Client()
    response = client.models.generate_content(model="gemini-3-flash-preview", contents=prompt)

    sources = list({chunk.metadata.get("source", "") for chunk in chunks})

    return {
        "answer": response.text,
        "sources": sources
    }


@app.post("/ask")
def query():
    body       = request.get_json()
    user_query = body.get("query")
    top_k      = 5

    if not user_query:
        return jsonify({"error": "query is required"}), 400

    chunks = get_relevant_chunks(user_query, top_k)

    if not chunks:
        return jsonify({"answer": "the answer is not available", "sources": []})

    response = generate_answer(chunks, user_query)

    return jsonify({"answer": response["answer"]})


if __name__ == "__main__":
    app.run(debug=True, port=8000)
