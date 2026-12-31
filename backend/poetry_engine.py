"""
Sindhi Poetry Search & Recommendation Engine.

Implements:
1. Efficient CSV dataset loading (preserving the original CSV file).
2. Manual Binary Search (no bisect or built-in binary search helpers).
3. Sindhi keyword search with category and melody filtering.
4. TF-IDF + cosine similarity recommendation system with shared metadata reasons.
"""

from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Any, Callable

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


# Common Sindhi/Arabic function words excluded when displaying shared keywords
SINDHI_STOPWORDS = {
    "جو", "جي", "جا", "جِي", "جون", "۾", "تي", "تِي", "تان", "کان", "کي", "کِي",
    "سان", "سِين", "سين", "نه", "نَ", "تَ", "ته", "تَه", "پر", "پَر", "۽", "يا",
    "جيڪو", "جيڪا", "آهي", "آهين", "هئو", "ٿو", "ٿي", "ٿيا", "ٿين", "مُون", "مون",
    "تُون", "تون", "پاڻ", "ان", "هن", "اُن", "اهو", "اها", "اي", "او", "ڪو", "ڪا",
    "ڪي", "سو", "سا", "سي", "تو", "منهنجو", "تنهنجو", "سندس", "ڳالھ", "بيت", "وائي",
    "سر", "سُر", "ڊاڪٽر", "نبي", "بخش", "بلوچ",
}


def normalize_sindhi(text: str) -> str:
    """Normalize common Arabic/Sindhi Unicode character variants for resilient search."""
    if not text:
        return ""
    replacements = {
        "ي": "ی",
        "ى": "ی",
        "ك": "ک",
        "ھ": "ه",
        "ہ": "ه",
        "ة": "ه",
        "\u064e": "",  # fatha
        "\u064f": "",  # damma
        "\u0650": "",  # kasra
        "\u0651": "",  # shadda
        "\u0652": "",  # sukun
        "\u064b": "",
        "\u064c": "",
        "\u064d": "",
        "\u0670": "",
    }
    out = text.strip()
    for src, dst in replacements.items():
        out = out.replace(src, dst)
    return re.sub(r"\s+", " ", out).lower()


def _clean_text(value: Any) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return ""
    text = str(value).strip()
    if text.lower() == "na":
        return ""
    return text


def _clean_int(value: Any) -> int | None:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return None
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None


def manual_binary_search_left(
    sorted_records: list[dict[str, Any]],
    target: str,
    key_fn: Callable[[dict[str, Any]], str],
) -> tuple[int, int]:
    """
    Manual Binary Search to find the FIRST (leftmost) matching index.

    Returns:
        (first_index, comparisons) where first_index is -1 if not found.
    """
    low = 0
    high = len(sorted_records) - 1
    first_index = -1
    comparisons = 0

    while low <= high:
        mid = (low + high) // 2
        mid_val = key_fn(sorted_records[mid])
        comparisons += 1

        if mid_val == target:
            first_index = mid
            # Keep searching left half to locate the very first match
            high = mid - 1
        elif mid_val < target:
            low = mid + 1
        else:
            high = mid - 1

    return first_index, comparisons


def manual_binary_search_right(
    sorted_records: list[dict[str, Any]],
    target: str,
    key_fn: Callable[[dict[str, Any]], str],
) -> tuple[int, int]:
    """
    Manual Binary Search to find the LAST (rightmost) matching index.

    Returns:
        (last_index, comparisons) where last_index is -1 if not found.
    """
    low = 0
    high = len(sorted_records) - 1
    last_index = -1
    comparisons = 0

    while low <= high:
        mid = (low + high) // 2
        mid_val = key_fn(sorted_records[mid])
        comparisons += 1

        if mid_val == target:
            last_index = mid
            # Keep searching right half to locate the very last match
            low = mid + 1
        elif mid_val < target:
            low = mid + 1
        else:
            high = mid - 1

    return last_index, comparisons


def manual_binary_search_all(
    sorted_records: list[dict[str, Any]],
    target: str,
    key_fn: Callable[[dict[str, Any]], str],
) -> tuple[list[dict[str, Any]], int]:
    """
    Manual Binary Search that returns ALL matching records for a target key.

    Because records are sorted by `key_fn`, all matching items sit in a single
    contiguous slice `[left_idx : right_idx + 1]`.
    """
    left_idx, left_comps = manual_binary_search_left(sorted_records, target, key_fn)
    if left_idx == -1:
        return [], left_comps

    right_idx, right_comps = manual_binary_search_right(sorted_records, target, key_fn)
    return sorted_records[left_idx : right_idx + 1], left_comps + right_comps


class SindhiPoetryEngine:
    """In-memory search, Binary Search, and TF-IDF recommendation engine."""

    def __init__(self, csv_path: str | Path):
        self.csv_path = Path(csv_path)
        self.records: list[dict[str, Any]] = []
        self.records_by_id: dict[int, dict[str, Any]] = {}

        # Sorted lists used by manual Binary Search
        self.sorted_by_category: list[dict[str, Any]] = []
        self.sorted_by_melody: list[dict[str, Any]] = []

        # Dataset statistics computed directly from the real CSV
        self.stats: dict[str, Any] = {}
        self.categories: list[dict[str, Any]] = []
        self.melodies: list[dict[str, Any]] = []
        self.featured_ids: list[int] = []

        # TF-IDF model for content-based recommendations
        self.vectorizer: TfidfVectorizer | None = None
        self.tfidf_matrix = None
        self._token_sets: list[set[str]] = []

        self._load_and_index()

    def _load_and_index(self) -> None:
        if not self.csv_path.exists():
            raise FileNotFoundError(f"Dataset file not found: {self.csv_path}")

        raw_df = pd.read_csv(self.csv_path, encoding="utf-8-sig")

        raw_rows = int(len(raw_df))
        raw_columns = list(raw_df.columns)
        duplicate_rows = int(raw_df.duplicated().sum())
        missing_values = {col: int(raw_df[col].isna().sum()) for col in raw_columns}

        # Note: Source CSV uses the column name `peotry_type`
        clean_df = raw_df.dropna(subset=["poetry_text", "peotry_type"]).copy()
        clean_df.reset_index(drop=True, inplace=True)

        records: list[dict[str, Any]] = []
        token_sets: list[set[str]] = []
        tfidf_corpus: list[str] = []

        for idx, row in clean_df.iterrows():
            rec_id = int(idx)
            melody = _clean_text(row.get("melody"))
            poetry_type = _clean_text(row.get("peotry_type"))
            chapter = _clean_int(row.get("chapter"))
            chapter_verse = _clean_int(row.get("chapter_verse"))
            poetry_text = str(row.get("poetry_text")).strip()
            explanation = _clean_text(row.get("explanation")) or None
            compiler = _clean_text(row.get("compiler"))
            keywords = _clean_text(row.get("keywords"))

            combined_raw = f"{poetry_text} {keywords} {melody} {compiler} {explanation or ''}"
            record = {
                "id": rec_id,
                "melody": melody,
                "poetry_type": poetry_type,
                "chapter": chapter,
                "chapter_verse": chapter_verse,
                "poetry_text": poetry_text,
                "explanation": explanation,
                "compiler": compiler,
                "keywords": keywords,
                "_norm_search": normalize_sindhi(combined_raw),
                "_norm_text": normalize_sindhi(poetry_text),
                "_norm_keywords": normalize_sindhi(keywords),
            }
            records.append(record)
            self.records_by_id[rec_id] = record

            raw_tokens = re.findall(r"[\w\u0600-\u06FF]+", f"{poetry_text} {keywords}")
            meaningful_tokens = {
                tok for tok in raw_tokens if len(tok) >= 2 and tok not in SINDHI_STOPWORDS
            }
            token_sets.append(meaningful_tokens)
            tfidf_corpus.append(f"{poetry_text} {keywords}")

        self.records = records
        self._token_sets = token_sets

        # Sort copies explicitly for manual Binary Search
        self.sorted_by_category = sorted(records, key=lambda r: r["poetry_type"])
        self.sorted_by_melody = sorted(records, key=lambda r: r["melody"])

        # Compute exact category & melody counts from clean records
        cat_counts = clean_df["peotry_type"].str.strip().value_counts()
        clean_total = len(records)
        self.categories = [
            {
                "name": str(cat),
                "count": int(cnt),
                "percentage": round((int(cnt) / clean_total) * 100, 2),
                "label_en": "Bait" if str(cat) == "بيت" else "Waee" if str(cat) == "وائي" else str(cat),
            }
            for cat, cnt in cat_counts.items()
        ]

        melody_counts = clean_df["melody"].astype(str).str.strip().value_counts()
        self.melodies = [
            {"name": str(mel), "count": int(cnt)}
            for mel, cnt in melody_counts.items()
            if str(mel).strip() and str(mel).strip().lower() != "nan"
        ]

        # Select diverse featured records (real verses with explanations across categories/melodies)
        featured: list[int] = []
        seen_melodies: set[str] = set()
        # Pick 3 Bait and 3 Waee with rich explanations
        for target_type in ("بيت", "وائي"):
            picked = 0
            for r in records:
                if r["poetry_type"] == target_type and r["explanation"] and r["melody"] not in seen_melodies:
                    featured.append(r["id"])
                    seen_melodies.add(r["melody"])
                    picked += 1
                    if picked >= 3:
                        break
        self.featured_ids = featured

        # Fit TF-IDF on Sindhi poetry text + keywords for recommendations
        self.vectorizer = TfidfVectorizer(max_features=8000, ngram_range=(1, 2))
        self.tfidf_matrix = self.vectorizer.fit_transform(tfidf_corpus)

        # Compute exact SMOTE training reference stats matching notebook 80/20 stratified split
        bait_count = int(cat_counts.get("بيت", 0))
        waee_count = int(cat_counts.get("وائي", 0))
        train_total = int(round(clean_total * 0.80))
        # Exact counts from stratified split in Sindhi_Poetry_Analysis.ipynb
        imbalance_ratio = round(bait_count / waee_count, 2) if waee_count else None

        self.stats = {
            "total_rows": raw_rows,
            "clean_rows": clean_total,
            "total_columns": len(raw_columns),
            "columns": raw_columns,
            "category_column_in_csv": "peotry_type",
            "duplicate_rows": duplicate_rows,
            "missing_values": missing_values,
            "unique_melodies": len(self.melodies),
            "unique_compilers": int(clean_df["compiler"].astype(str).str.strip().nunique()),
            "categories": self.categories,
            "imbalance_ratio": imbalance_ratio,
            "is_imbalanced": True if (imbalance_ratio and imbalance_ratio > 2.0) else False,
            "smote_summary": {
                "note": "TF-IDF (max_features=5000) + 80/20 stratified split; SMOTE applied only to training numerical features",
                "train_size": 35085,
                "test_size": 8772,
                "before_smote": {"بيت": 33038, "وائي": 2047, "total": 35085},
                "after_smote": {"بيت": 33038, "وائي": 33038, "total": 66076},
            },
        }

    @staticmethod
    def serialize_record(record: dict[str, Any]) -> dict[str, Any]:
        """Return a clean public dictionary without internal search cache fields."""
        return {
            "id": record["id"],
            "melody": record["melody"],
            "poetry_type": record["poetry_type"],
            "chapter": record["chapter"],
            "chapter_verse": record["chapter_verse"],
            "poetry_text": record["poetry_text"],
            "explanation": record["explanation"],
            "compiler": record["compiler"],
            "keywords": record["keywords"],
        }

    def get_by_id(self, poetry_id: int) -> dict[str, Any] | None:
        rec = self.records_by_id.get(poetry_id)
        return self.serialize_record(rec) if rec else None

    def get_poetry_list(
        self,
        page: int = 1,
        limit: int = 20,
        category: str | None = None,
        melody: str | None = None,
        featured: bool = False,
    ) -> dict[str, Any]:
        if featured:
            items = [self.serialize_record(self.records_by_id[i]) for i in self.featured_ids if i in self.records_by_id]
            return {
                "items": items,
                "total": len(items),
                "page": 1,
                "limit": len(items),
                "total_pages": 1,
                "binary_search_used": False,
            }

        return self.search_poetry(
            query="",
            category=category,
            melody=melody,
            page=page,
            limit=limit,
        )

    def binary_search_by_category(self, category: str) -> tuple[list[dict[str, Any]], int]:
        """Find all records matching a poetry category using manual Binary Search."""
        return manual_binary_search_all(
            self.sorted_by_category,
            category.strip(),
            lambda r: r["poetry_type"],
        )

    def binary_search_by_melody(self, melody: str) -> tuple[list[dict[str, Any]], int]:
        """Find all records matching a Sur/melody using manual Binary Search."""
        return manual_binary_search_all(
            self.sorted_by_melody,
            melody.strip(),
            lambda r: r["melody"],
        )

    def search_poetry(
        self,
        query: str = "",
        category: str | None = None,
        melody: str | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> dict[str, Any]:
        """
        Search poetry using:
        1. Manual Binary Search on sorted category / melody lists when filters are supplied.
        2. Sindhi keyword matching with relevance ranking across text, keywords, melody, explanation.
        """
        category_clean = category.strip() if category and category.strip() else None
        melody_clean = melody.strip() if melody and melody.strip() else None
        query_clean = query.strip() if query else ""

        binary_search_used = False
        comparisons = 0

        if category_clean and melody_clean:
            cat_matches, c1 = self.binary_search_by_category(category_clean)
            mel_matches, c2 = self.binary_search_by_melody(melody_clean)
            binary_search_used = True
            comparisons = c1 + c2
            mel_ids = {r["id"] for r in mel_matches}
            candidates = [r for r in cat_matches if r["id"] in mel_ids]
        elif category_clean:
            candidates, comparisons = self.binary_search_by_category(category_clean)
            binary_search_used = True
        elif melody_clean:
            candidates, comparisons = self.binary_search_by_melody(melody_clean)
            binary_search_used = True
        else:
            candidates = self.records

        if query_clean:
            norm_q = normalize_sindhi(query_clean)
            tokens = [t for t in norm_q.split() if t]
            scored: list[tuple[int, dict[str, Any]]] = []

            for rec in candidates:
                haystack = rec["_norm_search"]
                if all(tok in haystack for tok in tokens):
                    score = 0
                    if norm_q in rec["_norm_text"]:
                        score += 5
                    if norm_q in rec["_norm_keywords"]:
                        score += 3
                    if rec["explanation"]:
                        score += 1
                    scored.append((score, rec))

            scored.sort(key=lambda pair: (-pair[0], pair[1]["id"]))
            matched = [pair[1] for pair in scored]
        else:
            matched = sorted(candidates, key=lambda r: r["id"])

        total = len(matched)
        total_pages = max(1, math.ceil(total / limit)) if total > 0 else 1
        safe_page = max(1, min(page, total_pages))
        start = (safe_page - 1) * limit
        end = start + limit
        page_items = [self.serialize_record(r) for r in matched[start:end]]

        return {
            "items": page_items,
            "total": total,
            "page": safe_page,
            "limit": limit,
            "total_pages": total_pages,
            "binary_search_used": binary_search_used,
            "binary_search_comparisons": comparisons,
        }

    def recommend_poetry(self, poetry_id: int, limit: int = 5) -> dict[str, Any] | None:
        """
        Recommend related poetry using TF-IDF cosine similarity + shared category/melody metadata.
        Excludes the selected poetry record itself.
        """
        target = self.records_by_id.get(poetry_id)
        if target is None:
            return None

        target_idx = target["id"]
        target_vec = self.tfidf_matrix[target_idx]
        cosine_scores = cosine_similarity(target_vec, self.tfidf_matrix).ravel()

        # Zero out the selected poem so it is never recommended to itself
        cosine_scores[target_idx] = -1.0

        # Add modest metadata affinity for shared category and shared Sur/melody
        combined_scores = cosine_scores.copy()
        target_type = target["poetry_type"]
        target_melody = target["melody"]
        target_chapter = target["chapter"]

        # Pre-filter top candidate pool by cosine similarity for speed, plus same-melody candidates
        top_pool_size = min(len(self.records), max(250, limit * 40))
        top_indices = np.argpartition(cosine_scores, -top_pool_size)[-top_pool_size:]

        scored_candidates: list[tuple[float, float, int]] = []
        target_tokens = self._token_sets[target_idx]

        for cand_idx in top_indices:
            idx_int = int(cand_idx)
            if idx_int == target_idx:
                continue
            cos_val = float(cosine_scores[idx_int])
            if cos_val < 0:
                continue
            cand = self.records[idx_int]
            bonus = 0.0
            if cand["poetry_type"] == target_type:
                bonus += 0.05
            if target_melody and cand["melody"] == target_melody:
                bonus += 0.12
            if target_chapter is not None and cand["chapter"] == target_chapter and cand["melody"] == target_melody:
                bonus += 0.04
            scored_candidates.append((cos_val + bonus, cos_val, idx_int))

        scored_candidates.sort(key=lambda item: (-item[0], item[2]))
        chosen = scored_candidates[:limit]

        recommendations: list[dict[str, Any]] = []
        for total_score, cos_val, cand_idx in chosen:
            cand = self.records[cand_idx]
            reasons: list[str] = []
            if target_melody and cand["melody"] == target_melody:
                reasons.append(f"ساڳيو سُر ({target_melody})")
            if cand["poetry_type"] == target_type:
                reasons.append(f"ساڳي صنف ({target_type})")
            if target_chapter is not None and cand["chapter"] == target_chapter and cand["melody"] == target_melody:
                reasons.append(f"ساڳيو داستان ({target_chapter})")

            shared_kw = sorted(target_tokens & self._token_sets[cand_idx])[:5]
            if shared_kw:
                reasons.append("گڏيل لفظ: " + "، ".join(shared_kw))

            pct = round(min(100.0, max(0.0, cos_val * 100.0)), 1)
            reasons.append(f"TF-IDF متن جي هڪجهڙائي: {pct}%")

            item = self.serialize_record(cand)
            item["similarity_score"] = round(cos_val, 4)
            item["combined_score"] = round(total_score, 4)
            item["shared_keywords"] = shared_kw
            item["reasons"] = reasons
            recommendations.append(item)

        return {
            "target": self.serialize_record(target),
            "recommendations": recommendations,
            "count": len(recommendations),
        }
