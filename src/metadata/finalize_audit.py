
import json
from pathlib import Path
from collections import Counter

PROJECT_ROOT = Path(__file__).resolve().parents[2]

METADATA_FILE = (
    PROJECT_ROOT / "data" / "processed" / "tmdb_metadata.json"
)

REPORT_FILE = (
    PROJECT_ROOT / "data" / "processed" / "enrichment_report.json"
)

# Films whose TMDB matches are confirmed after manual review.
confirmed_movies = {
    ("A Quiet Place Part II", "2020"):
        "Correct film. The actual release was delayed to 2021.",

    ("Kill", "2023"):
        "Accepted as the 2024 Indian action film; festival/release year differs.",

    ("Godzilla × Kong: The New Empire", "2024"):
        "Correct film. The title differs only in punctuation.",
}

# TV series and specials: exclude from the movie-only dataset.
non_movies = {
    ("Stranger Things 5: The Finale", "2025"),
    ("All of Us Are Dead", "2022"),
    ("Squid Game", "2021"),
    ("Adolescence", "2025"),
    ("Moon Knight", "2022"),
    ("Hawkeye", "2021"),
    ("Loki", "2021"),
    ("The Falcon and the Winter Soldier", "2021"),
    ("WandaVision", "2021"),
    ("Agatha All Along", "2024"),
    ("VisionQuest", "2026"),
}

with open(METADATA_FILE, "r", encoding="utf-8") as file:
    results = json.load(file)

updated = 0

for item in results.values():
    identity = (
        item.get("letterboxd_title"),
        str(item.get("letterboxd_year"))
    )

    if identity in confirmed_movies:
        if not item.get("metadata"):
            raise ValueError(
                f"Missing TMDB metadata for {identity[0]}"
            )

        item["status"] = "matched"
        item["match_method"] = "manual_audit"
        item["match_note"] = confirmed_movies[identity]
        updated += 1

    elif identity in non_movies:
        item["status"] = "excluded_non_movie"
        item["metadata"] = None
        item["match_method"] = "manual_audit"
        item["match_note"] = (
            "TV series or special; excluded from movie-only Taste DNA."
        )
        updated += 1

with open(METADATA_FILE, "w", encoding="utf-8") as file:
    json.dump(results, file, indent=4, ensure_ascii=False)

counts = Counter(
    item.get("status", "unknown")
    for item in results.values()
)

report = {
    "total_records": len(results),
    "matched": counts["matched"],
    "excluded_non_movie": counts["excluded_non_movie"],
    "needs_review": counts["needs_review"],
    "not_found": counts["not_found"],
    "errors": counts["error"],
}

with open(REPORT_FILE, "w", encoding="utf-8") as file:
    json.dump(report, file, indent=4)

print("Audit completed!")
print("Records manually classified:", updated)
print(json.dumps(report, indent=4))
