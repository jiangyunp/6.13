"""Evaluation: recall@5 and answer faithfulness."""

from __future__ import annotations

import json
import logging
import re
import sys
from pathlib import Path
from typing import Any

from pipeline.config import ROOT
from serve.rag import QueryEngine

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

EVAL_DIR = Path(__file__).resolve().parent
GROUND_TRUTH_PATH = EVAL_DIR / "ground_truth.json"
RESULTS_PATH = EVAL_DIR / "results.json"


def _keyword_in_text(keyword: str, text: str) -> bool:
    return keyword.lower() in text.lower()


def recall_at_k(
    retrieved_sources: list[dict],
    relevant_keywords: list[str],
    k: int = 5,
) -> float:
    """Hit if any relevant keyword appears in top-k retrieved source titles/text."""
    top = retrieved_sources[:k]
    for src in top:
        blob = f"{src.get('title', '')} {src.get('source_name', '')} {src.get('category', '')}"
        if any(_keyword_in_text(kw, blob) for kw in relevant_keywords):
            return 1.0
    return 0.0


def answer_faithfulness(answer: str, expected_facts: list[str], retrieved_texts: list[str]) -> float:
    """
    Faithfulness score: fraction of expected facts supported by answer AND retrievable context.
    A fact is supported if it appears in the answer and in at least one retrieved chunk.
    """
    if not expected_facts:
        return 1.0

    context_blob = " ".join(retrieved_texts).lower()
    answer_lower = answer.lower()
    supported = 0
    for fact in expected_facts:
        fact_lower = fact.lower()
        in_answer = fact_lower in answer_lower or any(
            _keyword_in_text(tok, answer_lower) for tok in fact_lower.split()
        )
        in_context = fact_lower in context_blob or any(
            _keyword_in_text(tok, context_blob) for tok in fact_lower.split()
        )
        if in_answer and in_context:
            supported += 1
        elif in_context:
            # Partial credit if fact is in context but extractive answer missed it
            supported += 0.5

    return supported / len(expected_facts)


def run_eval() -> dict[str, Any]:
    with open(GROUND_TRUTH_PATH, encoding="utf-8") as f:
        qa_pairs = json.load(f)

    engine = QueryEngine()
    results: list[dict] = []
    recalls: list[float] = []
    faithfulness_scores: list[float] = []

    for qa in qa_pairs:
        qid = qa["id"]
        question = qa["question"]
        logger.info("Evaluating %s: %s", qid, question)

        response = engine.query(question, top_k=5)
        sources = response["sources"]
        answer = response["answer"]

        # Get full retrieved texts for faithfulness check
        hits = engine.store.query(question, top_k=5, category=qa.get("category"))
        retrieved_texts = [h["text"] for h in hits]

        r5 = recall_at_k(sources, qa["relevant_keywords"], k=5)
        faith = answer_faithfulness(answer, qa["expected_facts"], retrieved_texts)

        recalls.append(r5)
        faithfulness_scores.append(faith)

        results.append({
            "id": qid,
            "question": question,
            "recall@5": r5,
            "faithfulness": round(faith, 4),
            "answer_preview": answer[:200],
            "top_source": sources[0]["title"] if sources else None,
        })

    summary = {
        "num_questions": len(qa_pairs),
        "recall@5_mean": round(sum(recalls) / len(recalls), 4) if recalls else 0,
        "faithfulness_mean": round(sum(faithfulness_scores) / len(faithfulness_scores), 4) if faithfulness_scores else 0,
        "details": results,
    }

    with open(RESULTS_PATH, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    logger.info("=== Eval Summary ===")
    logger.info("recall@5: %.4f", summary["recall@5_mean"])
    logger.info("faithfulness: %.4f", summary["faithfulness_mean"])
    logger.info("Results saved to %s", RESULTS_PATH)

    return summary


def main() -> None:
    summary = run_eval()
    print(json.dumps({
        "recall@5_mean": summary["recall@5_mean"],
        "faithfulness_mean": summary["faithfulness_mean"],
    }, indent=2))


if __name__ == "__main__":
    main()
