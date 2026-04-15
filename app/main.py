from pathlib import Path

from fastapi import BackgroundTasks, Depends, FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse

from app.config import settings
from app.jobs import create_job, get_job, mark_job_failed, mark_job_finished, mark_job_running
from app.rag import answer_question, ingest_documents
from app.rate_limit import rate_limit
from app.schemas import AskRequest, AnswerResponse, HealthResponse, JobResponse, UploadResponse


app = FastAPI(
    title="RAG-Based Question Answering System",
    version="1.0.0",
)


def run_ingestion(job_id: str, file_paths: list[Path]) -> None:
    mark_job_running(job_id)
    try:
        summary = ingest_documents(file_paths)
        mark_job_finished(job_id, summary)
    except Exception as exc:
        mark_job_failed(job_id, str(exc))


@app.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    return HealthResponse(status="ok")


@app.post("/documents/upload", response_model=UploadResponse)
async def upload_documents(
    background_tasks: BackgroundTasks,
    request: Request,
    files: list[UploadFile] = File(...),
    _: None = Depends(rate_limit),
) -> UploadResponse:
    if not files:
        raise HTTPException(status_code=400, detail="Please upload at least one file.")

    saved_files: list[Path] = []

    for file in files:
        suffix = Path(file.filename or "").suffix.lower()
        if suffix not in settings.allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type: {suffix or 'unknown'}",
            )

        target = settings.uploads_dir / Path(file.filename).name
        content = await file.read()
        target.write_bytes(content)
        saved_files.append(target)

    all_uploaded_files = []
    for extension in settings.allowed_extensions:
        all_uploaded_files.extend(settings.uploads_dir.glob(f"*{extension}"))

    job = create_job(
        filenames=[path.name for path in saved_files],
        created_by=request.client.host if request.client else "unknown",
    )
    background_tasks.add_task(run_ingestion, job.job_id, all_uploaded_files)

    return UploadResponse(
        job_id=job.job_id,
        status=job.status,
        files=job.files,
        message="Files uploaded. Ingestion started in the background.",
    )


@app.get("/jobs/{job_id}", response_model=JobResponse)
def job_status(job_id: str, _: None = Depends(rate_limit)) -> JobResponse:
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    return job


@app.post("/questions/ask", response_model=AnswerResponse)
def ask_question(
    payload: AskRequest,
    _: None = Depends(rate_limit),
) -> AnswerResponse:
    try:
        result = answer_question(payload.question)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return AnswerResponse(**result)


@app.exception_handler(HTTPException)
async def http_exception_handler(_: Request, exc: HTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
    )
