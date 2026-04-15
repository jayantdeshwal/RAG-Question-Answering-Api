import json
import time
from pathlib import Path

import faiss
import numpy as np
from groq import Groq
from sentence_transformers import SentenceTransformer

from app.config import settings
from app.loaders import load_document


INDEX_PATH = settings.vectorstore_dir / "index.faiss"
METADATA_PATH = settings.vectorstore_dir / "metadata.json"

_embedding_model: SentenceTransformer | None = None


def get_embedding_model() -> SentenceTransformer:
    global _embedding_model
    if _embedding_model is None:
        _embedding_model = SentenceTransformer(settings.embedding_model)
    return _embedding_model


def split_text(text: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    cleaned = " ".join(text.split())
    if not cleaned:
        return []

    chunks: list[str] = []
    start = 0

    while start < len(cleaned):
        end = min(start + chunk_size, len(cleaned))
        chunk = cleaned[start:end]

        if end < len(cleaned):
            split_at = chunk.rfind(". ")
            if split_at > chunk_size // 2:
                end = start + split_at + 1
                chunk = cleaned[start:end]

        chunks.append(chunk.strip())
        if end == len(cleaned):
            break
        start = max(end - chunk_overlap, 0)

    return [chunk for chunk in chunks if chunk]


def build_prompt(question: str, chunks: list[dict]) -> str:
    context_parts = []
    for item in chunks:
        context_parts.append(f"Source: {item['source']}\nContent: {item['text']}")

    context = "\n\n".join(context_parts)
    return (
        "Answer the question only from the provided context. "
        "If the answer is stated clearly in the context, answer directly in one or two sentences. "
        "Only say the context is not enough when the answer is genuinely missing.\n\n"
        f"Question: {question}\n\n"
        f"Context:\n{context}"
    )


def save_index(index: faiss.IndexFlatIP, metadata: list[dict]) -> None:
    faiss.write_index(index, str(INDEX_PATH))
    METADATA_PATH.write_text(json.dumps(metadata, indent=2), encoding="utf-8")


def load_index() -> tuple[faiss.IndexFlatIP, list[dict]]:
    if not INDEX_PATH.exists() or not METADATA_PATH.exists():
        raise FileNotFoundError("No vector store found. Upload documents first.")

    index = faiss.read_index(str(INDEX_PATH))
    metadata = json.loads(METADATA_PATH.read_text(encoding="utf-8"))
    return index, metadata


def embed_texts(texts: list[str]) -> np.ndarray:
    model = get_embedding_model()
    vectors = model.encode(texts, normalize_embeddings=True)
    return np.array(vectors, dtype="float32")


def ingest_documents(file_paths: list[Path]) -> dict[str, int]:
    unique_paths = sorted({path.resolve() for path in file_paths})
    all_chunks: list[str] = []
    metadata: list[dict] = []

    for raw_path in unique_paths:
        path = Path(raw_path)
        text = load_document(path)
        chunks = split_text(text, settings.chunk_size, settings.chunk_overlap)

        for position, chunk in enumerate(chunks):
            metadata.append(
                {
                    "source": path.name,
                    "chunk_id": position,
                    "text": chunk,
                }
            )
            all_chunks.append(chunk)

    if not all_chunks:
        raise ValueError("No readable text was found in the uploaded documents.")

    embeddings = embed_texts(all_chunks)
    index = faiss.IndexFlatIP(embeddings.shape[1])
    index.add(embeddings)
    save_index(index, metadata)

    return {
        "document_count": len(unique_paths),
        "chunk_count": len(all_chunks),
    }


def retrieve_chunks(question: str) -> list[dict]:
    index, metadata = load_index()
    query_vector = embed_texts([question])
    scores, positions = index.search(query_vector, settings.top_k)

    results: list[dict] = []
    for score, position in zip(scores[0], positions[0]):
        if position == -1:
            continue

        item = metadata[position].copy()
        item["score"] = round(float(score), 4)
        item["preview"] = item["text"][:180]
        results.append(item)

    return results


def generate_answer(question: str, chunks: list[dict]) -> str:
    if not settings.groq_api_key:
        raise RuntimeError("Missing GROQ_API_KEY in the environment.")

    client = Groq(api_key=settings.groq_api_key)
    prompt = build_prompt(question, chunks)
    response = client.chat.completions.create(
        model=settings.groq_model,
        temperature=0,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a careful document question answering assistant. "
                    "When the retrieved context contains the answer explicitly, respond with that answer clearly. "
                    "Do not refuse if the answer is present in the context."
                ),
            },
            {"role": "user", "content": prompt},
        ],
    )
    return response.choices[0].message.content.strip()


def answer_question(question: str) -> dict:
    start = time.perf_counter()
    chunks = retrieve_chunks(question)

    if not chunks:
        raise ValueError("No relevant chunks were found. Upload documents first.")

    answer = generate_answer(question, chunks)
    latency_ms = round((time.perf_counter() - start) * 1000, 2)

    return {
        "answer": answer,
        "sources": sorted({item["source"] for item in chunks}),
        "latency_ms": latency_ms,
        "retrieved_chunks": [
            {
                "source": item["source"],
                "score": item["score"],
                "preview": item["preview"],
            }
            for item in chunks
        ],
    }
