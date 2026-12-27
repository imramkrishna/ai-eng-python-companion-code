from pathlib import Path

from services.atlas_ai.evals.golden import GoldenExample, load_golden

DATA = Path(__file__).resolve().parents[2] / "data"
GOLDEN = load_golden(DATA / "eval/atlas_golden.jsonl", DATA / "docs")
ANSWERABLE: list[GoldenExample] = [ex for ex in GOLDEN if ex.relevant_docs]
MULTI_DOC: list[GoldenExample] = [ex for ex in GOLDEN if ex.type == "multi_doc"]
