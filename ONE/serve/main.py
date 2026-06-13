"""FastAPI serve layer."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from serve.rag import QueryEngine

_engine: QueryEngine | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _engine
    _engine = QueryEngine()
    yield
    _engine = None


app = FastAPI(
    title="Mining RAG API",
    description="矿业新闻 + 政策 + 价格 三源聚合查询接口",
    version="1.0.0",
    lifespan=lifespan,
)


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=2, examples=["近7天澳洲锂出口政策有何变化?"])
    top_k: int = Field(default=5, ge=1, le=20)


class QueryResponse(BaseModel):
    question: str
    answer: str
    sources: list[dict[str, Any]]
    filters_applied: dict[str, Any]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/stats")
def stats() -> dict[str, Any]:
    if _engine is None:
        raise HTTPException(503, "Engine not ready")
    return {"vector_chunks": _engine.store.count()}


@app.post("/query", response_model=QueryResponse)
def query(req: QueryRequest) -> QueryResponse:
    if _engine is None:
        raise HTTPException(503, "Engine not ready")
    result = _engine.query(req.question, top_k=req.top_k)
    return QueryResponse(**result)
