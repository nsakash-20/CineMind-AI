import json
from pathlib import Path

DATA_DIR = Path("data/processed")

FILES = {
    "Baseline": DATA_DIR / "taste_bridge_recommendations.json",
    "V2 Cleaned": DATA_DIR / "taste_bridge_recommendations_v2.json"
}

TARGET = "Oppenheimer"

for version, path in FILES.items():

    with open(path, "r", encoding="utf-8") as file:
        movies = json.load(file)

    movie = next(
        (m for m in movies if m["title"] == TARGET),
        None
    )

    print(f"\n{'=' * 60}")
    print(version)
    print("=" * 60)

    if not movie:
        print("Movie not found")
        continue

    for evidence_type in [
        "supporting_evidence",
        "opposing_evidence"
    ]:

        evidence = movie.get(evidence_type, [])

        print(f"\n{evidence_type}:")

        if evidence:
            print(json.dumps(
                evidence[0],
                indent=4,
                ensure_ascii=False
            ))
        else:
            print("No evidence")
