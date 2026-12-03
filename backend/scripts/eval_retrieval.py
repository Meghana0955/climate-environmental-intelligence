"""
Measure retrieval quality on a labelled question set.

Each case in eval/retrieval_eval.json has a question and a short `expect`
phrase that must appear in a retrieved chunk for the answer to be findable.
Reports hit-rate@k (was the right passage in the top k?) and MRR.

Usage (from backend/):
    python -m scripts.eval_retrieval [--mode vector|hybrid] [--misses]
"""

import argparse
import json
import re
from pathlib import Path

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.services.retriever import retrieve_relevant_documents

EVAL_PATH = Path(__file__).resolve().parents[1] / "eval" / "retrieval_eval.json"
KS = (1, 3, 5)


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("*", "").replace("#", "")).strip().lower()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", default="vector", choices=["vector", "hybrid"])
    parser.add_argument("--misses", action="store_true", help="list questions missed at k=5")
    args = parser.parse_args()

    cases = json.loads(EVAL_PATH.read_text(encoding="utf-8"))

    # Guard against typos in the eval set: every phrase must exist in the corpus.
    corpus = norm(" ".join(p.read_text(encoding="utf-8") for p in Path(get_settings().knowledge_base_dir).glob("*.txt")))
    bad = [c["q"] for c in cases if norm(c["expect"]) not in corpus]
    if bad:
        raise SystemExit(f"Eval phrases not found in the corpus for: {bad}")

    hits = {k: 0 for k in KS}
    reciprocal = 0.0
    missed = []
    with SessionLocal() as db:
        for case in cases:
            results = retrieve_relevant_documents(db, case["q"], top_k=max(KS), mode=args.mode)
            rank = next((i for i, r in enumerate(results, 1) if norm(case["expect"]) in norm(r["text"])), None)
            for k in KS:
                hits[k] += rank is not None and rank <= k
            reciprocal += 1 / rank if rank else 0
            if rank is None:
                missed.append(case["q"])

    n = len(cases)
    print(f"mode={args.mode}  questions={n}")
    for k in KS:
        print(f"  hit-rate@{k}: {hits[k] / n:.1%}  ({hits[k]}/{n})")
    print(f"  MRR: {reciprocal / n:.3f}")
    if args.misses and missed:
        print("  missed at k=5:")
        for q in missed:
            print(f"    - {q}")


if __name__ == "__main__":
    main()
