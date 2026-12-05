
import json
from pathlib import Path
from collections import Counter

DATA_DIR = Path("data/processed")

FILES = {
    "Baseline": DATA_DIR / "taste_bridge_recommendations.json",
    "V2 Cleaned": DATA_DIR / "taste_bridge_recommendations_v2.json"
}

CATEGORIES = ["genres", "directors", "cast", "keywords"]

def load_data(path):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)

def audit_evidence(movie):
    evidence = (
        movie.get("supporting_evidence", [])
        + movie.get("opposing_evidence", [])
    )

    counts = Counter()

    for item in evidence:
        breakdown = item.get("breakdown", {})

        active = [
            category
            for category in CATEGORIES
            if breakdown.get(category, 0) > 0
        ]

        counts[len(active)] += 1

    return counts, len(evidence)


datasets = {
    name: load_data(path)
    for name, path in FILES.items()
}

baseline_map = {
    str(movie["tmdb_id"]): movie
    for movie in datasets["Baseline"]
}

v2_map = {
    str(movie["tmdb_id"]): movie
    for movie in datasets["V2 Cleaned"]
}

print("\nTASTE BRIDGE - EVIDENCE QUALITY AUDIT")
print("=" * 60)

for movie in datasets["Baseline"][:10]:

    movie_id = str(movie["tmdb_id"])
    cleaned = v2_map.get(movie_id)

    if not cleaned:
        continue

    print(f"\n{movie['title']}")

    for label, record in [
        ("Baseline", movie),
        ("V2 Cleaned", cleaned)
    ]:

        counts, total = audit_evidence(record)

        print(f"  {label} ({total} displayed evidence records):")

        for level in range(1, 5):
            print(
                f"    {level} active feature(s): "
                f"{counts[level]}"
            )

print("\nAUDIT COMPLETE")
