# RAG-Based Question Answering System

This project is a simple FastAPI service for document question answering. Users can upload TXT and PDF files, the system chunks and embeds them in the background, stores embeddings in FAISS, and answers questions using retrieval-augmented generation.

## Tech Stack

- FastAPI
- FAISS
- sentence-transformers
- Groq API
- Pydantic

## Project Structure

```text
app/
  main.py
  config.py
  schemas.py
  rag.py
  loaders.py
  jobs.py
  rate_limit.py
data/
  uploads/
  vectorstore/
  jobs/
docs/
  architecture.md
  system_notes.md
sample_documents/
tests/
```

## Setup

1. Create a virtual environment.
2. Install dependencies.
3. Copy `.env.example` to `.env`.
4. Add your Groq API key.
5. Start the server.

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

You can also start it with:

```bash
python run.py
```

## Environment Variables

```env
GROQ_API_KEY=your_key_here
GROQ_MODEL=llama-3.1-8b-instant
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
CHUNK_SIZE=700
CHUNK_OVERLAP=120
TOP_K=4
MAX_REQUESTS_PER_MINUTE=20
```

## API Endpoints

### `GET /health`

Checks if the API is running.

### `POST /documents/upload`

Uploads one or more TXT or PDF files and starts ingestion in the background.

Form-data:

- `files`: one or more files

Example:

```bash
curl -X POST "http://127.0.0.1:8000/documents/upload" \
  -F "files=@sample_documents/employee_policy.txt" \
  -F "files=@sample_documents/benefits_guide.pdf"
```

### `GET /jobs/{job_id}`

Returns ingestion job status.

Example:

```bash
curl "http://127.0.0.1:8000/jobs/YOUR_JOB_ID"
```

### `POST /questions/ask`

Answers a question using the uploaded documents.

```json
{
  "question": "What does the leave policy say about remote work?"
}
```

Example:

```bash
curl -X POST "http://127.0.0.1:8000/questions/ask" \
  -H "Content-Type: application/json" \
  -d "{\"question\": \"What does the benefits guide say about reimbursement claims?\"}"
```

## Example Flow

1. Upload documents with `/documents/upload`
2. Wait until the job becomes `completed`
3. Ask a question with `/questions/ask`

## Sample Documents

The `sample_documents` folder includes a TXT file and a PDF file so the API can be tested quickly.

## Notes

- Embedding storage is local and uses FAISS.
- Ingestion runs in the background using FastAPI `BackgroundTasks`.
- Basic rate limiting is applied per IP and endpoint.

More details are in [docs/system_notes.md](docs/system_notes.md) and [docs/architecture.md](docs/architecture.md).
