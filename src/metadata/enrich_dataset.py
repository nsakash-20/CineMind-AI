
import json
import re
import time
from pathlib import Path
from difflib import SequenceMatcher

import pandas as pd

from tmdb_client import TMDBClient


PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = PROJECT_ROOT / "data" / "processed" / "movies.csv"
OUTPUT_FILE = PROJECT_ROOT / "data" / "processed" / "tmdb_metadata.json"
REPORT_FILE = PROJECT_ROOT / "data" / "processed" / "enrichment_report.json"


def normalize_title(title):
    title = str(title).lower()
    return re.sub(r"[^a-z0-9]", "", title)


def get_movie_key(row):
    uri = row.get("letterboxd_uri")

    if pd.notna(uri) and str(uri).strip():
        return str(uri)

    return f"{row['title']}_{row.get('year', '')}"


def validate_match(original_title, original_year, metadata):
    tmdb_title = metadata.get("title", "")

    title_similarity = SequenceMatcher(
        None,
        normalize_title(original_title),
        normalize_title(tmdb_title)
    ).ratio()

    release_date = metadata.get("release_date", "")
    tmdb_year = release_date[:4] if release_date else ""

    year_matches = (
        original_year is not None
        and tmdb_year == str(original_year)
    )

    if title_similarity == 1.0 and year_matches:
        return "matched"

    return "needs_review"


def save_results(results):
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    temporary_file = OUTPUT_FILE.with_suffix(".tmp")

    with open(temporary_file, "w", encoding="utf-8") as file:
        json.dump(results, file, indent=4, ensure_ascii=False)

    temporary_file.replace(OUTPUT_FILE)


def main():

    df = pd.read_csv(INPUT_FILE)

    watched_movies = df[df["watched"].fillna(False).astype(bool)]

    print("Total records:", len(df))
    print("Watched movies:", len(watched_movies))

    client = TMDBClient()

    if OUTPUT_FILE.exists():
        with open(OUTPUT_FILE, "r", encoding="utf-8") as file:
            results = json.load(file)
    else:
        results = {}

    total = len(watched_movies)

    for index, (_, row) in enumerate(
        watched_movies.iterrows(), start=1
    ):

        title = str(row["title"]).strip()

        year = (
            int(row["year"])
            if pd.notna(row["year"])
            else None
        )

        key = get_movie_key(row)

        existing = results.get(key, {})

        if existing.get("status") in {
            "matched",
            "needs_review"
        }:
            metadata = existing.get("metadata", {})

            if "belongs_to_collection" in metadata:
                print(f"[{index}/{total}] Cached: {title}")
                continue

        print(f"\n[{index}/{total}] Processing: {title} ({year})")

        try:
            metadata = client.enrich_movie(title, year)

            if not metadata:
                results[key] = {
                    "letterboxd_title": title,
                    "letterboxd_year": year,
                    "status": "not_found"
                }

                print("  Movie not found.")
                save_results(results)
                continue

            status = validate_match(
                title,
                year,
                metadata
            )

            results[key] = {
                "letterboxd_title": title,
                "letterboxd_year": year,
                "status": status,
                "metadata": metadata
            }

            print("  TMDB title:", metadata.get("title"))
            print("  Match status:", status)

        except Exception as error:
            results[key] = {
                "letterboxd_title": title,
                "letterboxd_year": year,
                "status": "error",
                "error": str(error)
            }

            print("  Error:", error)

        # Save after every movie to preserve progress.
        save_results(results)

        time.sleep(0.3)

    matched = sum(
        item["status"] == "matched"
        for item in results.values()
    )

    review = sum(
        item["status"] == "needs_review"
        for item in results.values()
    )

    not_found = sum(
        item["status"] == "not_found"
        for item in results.values()
    )

    errors = sum(
        item["status"] == "error"
        for item in results.values()
    )

    report = {
        "total_watched": total,
        "matched": matched,
        "needs_review": review,
        "not_found": not_found,
        "errors": errors
    }

    with open(REPORT_FILE, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print("\n========== ENRICHMENT REPORT ==========")
    print(json.dumps(report, indent=4))


if __name__ == "__main__":
    main()
