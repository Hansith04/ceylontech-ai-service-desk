
from time import perf_counter

from fastapi import FastAPI, HTTPException

from backend.schemas import AskRequest
from src.retrieval.hybrid import search
from src.rag.answer import generate_answer
from src.rag.conversation import prepare_retrieval_query
from src.rag.provider import ProviderUnavailableError


app = FastAPI(title="CeylonTech AI Service Desk")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask")
def ask(request: AskRequest):
    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=422,
            detail="Question cannot be empty."
        )

    history = [
        message.model_dump()
        for message in request.history
    ]

    start_time = perf_counter()

    try:
        retrieval_query = prepare_retrieval_query(question, history)
        hits = search(retrieval_query, k=5)

        result = generate_answer(
            question=retrieval_query,
            hits=hits,
            history=history
        )

    except (RuntimeError, ProviderUnavailableError) as error:
        raise HTTPException(
            status_code=503,
            detail=str(error)
        ) from error

    latency_ms = (perf_counter() - start_time) * 1000

    return {
        **result,
        "latency_ms": round(latency_ms, 2)
    }
