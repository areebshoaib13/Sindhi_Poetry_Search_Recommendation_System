"""
Standalone demonstration script for Section 2:
- Manual Binary Search (category and melody, multiple matches, unsuccessful case)
- Sindhi keyword search with category filtering
- TF-IDF + cosine similarity Recommendation System (excluding self, configurable N)
"""

from pathlib import Path
from poetry_engine import SindhiPoetryEngine

DATASET_PATH = Path(__file__).resolve().parent.parent / "Sindhi_Poetry_Dataset.csv"


def main():
    print("Loading Sindhi Poetry Dataset...")
    engine = SindhiPoetryEngine(DATASET_PATH)
    print(f"Loaded {len(engine.records):,} clean records.\n")

    print("=== 1. Manual Binary Search Demo ===")
    waee_matches, waee_comps = engine.binary_search_by_category("وائي")
    print(f"Binary Search category='وائي': found {len(waee_matches):,} matches in {waee_comps} comparisons")

    kalyan_matches, kalyan_comps = engine.binary_search_by_melody("سُر ڪلياڻ")
    print(f"Binary Search melody='سُر ڪلياڻ': found {len(kalyan_matches):,} matches in {kalyan_comps} comparisons")

    missing, missing_comps = engine.binary_search_by_category("غيرموجود")
    print(f"Binary Search category='غيرموجود' (unsuccessful): found {len(missing)} matches in {missing_comps} comparisons\n")

    print("=== 2. Sindhi Keyword Search + Category Filter Demo ===")
    search_res = engine.search_poetry(query="الله", category="وائي", page=1, limit=3)
    print(f"Query='الله' + Category='وائي' -> total={search_res['total']}, binary_search_used={search_res['binary_search_used']}")
    for item in search_res["items"]:
        first_line = item["poetry_text"].splitlines()[0]
        print(f"  - [#{item['id']}] ({item['melody']} | {item['poetry_type']}) {first_line}")

    print("\n=== 3. Recommendation System Demo ===")
    target_id = 0
    recs = engine.recommend_poetry(target_id, limit=3)
    print(f"Target [#{recs['target']['id']}]: {recs['target']['poetry_text'].splitlines()[0]}")
    for rec in recs["recommendations"]:
        print(f"  -> Recommended [#{rec['id']}] (score={rec['similarity_score']}): {rec['poetry_text'].splitlines()[0]}")
        print(f"     Reasons: {' | '.join(rec['reasons'])}")


if __name__ == "__main__":
    main()
