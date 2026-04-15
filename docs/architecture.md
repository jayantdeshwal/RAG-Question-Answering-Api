# Architecture

The API has a small flow:

1. User uploads TXT or PDF files
2. FastAPI saves the files and starts a background ingestion job
3. The ingestion step loads the files, chunks them, creates embeddings, and rebuilds the FAISS index
4. The question endpoint embeds the query, retrieves the top chunks, and sends them to the LLM
5. The API returns the answer, sources, similarity scores, and latency

## Diagram

```mermaid
flowchart LR
    A[Client] --> B[FastAPI]
    B --> C[Upload Endpoint]
    C --> D[Background Ingestion]
    D --> E[TXT/PDF Loader]
    E --> F[Chunking]
    F --> G[Embedding Model]
    G --> H[FAISS Vector Store]
    A --> I[Question Endpoint]
    I --> J[Query Embedding]
    J --> H
    H --> K[Top Matching Chunks]
    K --> L[Groq LLM]
    L --> M[Answer + Sources]
```

There is also a `docs/architecture.drawio` file in the repository for a simple diagram source.
