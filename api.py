from tempfile import SpooledTemporaryFile

from fastapi import FastAPI, File, Form, UploadFile, HTTPException
from pydantic import BaseModel, Field

from src.pipeline import run_pipeline


app = FastAPI(
    title="Self-RAG Evidence Assistant API",
    description="A simple FastAPI backend for the Self-RAG Evidence Assistant project.",
    version="1.0.0",
)


class AskRequest(BaseModel):
    question: str
    top_k: int = Field(default=3, ge=1, le=5)
    min_score: float = Field(default=0.25, ge=0, le=1)


class APIUploadFile:
    def __init__(self, name: str, file: SpooledTemporaryFile):
        self.name = name
        self.file = file

    def read(self, *args, **kwargs):
        return self.file.read(*args, **kwargs)

    def seek(self, *args, **kwargs):
        return self.file.seek(*args, **kwargs)

    def tell(self):
        return self.file.tell()


@app.get("/")
def root():
    return {
        "message": "Self-RAG Evidence Assistant API is running.",
        "docs": "/docs",
    }


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": "Self-RAG Evidence Assistant API",
    }


@app.post("/ask")
def ask_question(request: AskRequest):
    raise HTTPException(status_code=400, detail="A document is required. Use /ask-file.")


@app.post("/ask-file")
async def ask_question_with_file(
    question: str = Form(...),
    top_k: int = Form(3, ge=1, le=5),
    min_score: float = Form(0.25, ge=0, le=1),
    file: UploadFile = File(...),
):
    if not question.strip():
        raise HTTPException(status_code=422, detail="Question must not be blank.")
    try:
        with SpooledTemporaryFile(max_size=1024 * 1024) as temp_file:
            total = 0
            while chunk := await file.read(64 * 1024):
                total += len(chunk)
                if total > 10 * 1024 * 1024:
                    raise HTTPException(status_code=413, detail="File exceeds 10 MiB.")
                temp_file.write(chunk)
            temp_file.seek(0)
            from starlette.concurrency import run_in_threadpool
            return await run_in_threadpool(
                run_pipeline,
                uploaded_files=[APIUploadFile(name=file.filename or "document", file=temp_file)],
                question=question,
                top_k=top_k,
                min_score=min_score,
            )
    finally:
        await file.close()
