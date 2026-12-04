
import json
from pathlib import Path

DATA_DIR = Path("data/processed")

with open(DATA_DIR / "taste_bridge_recommendations.json",
          "r", encoding="utf-8") as file:
    bridges = json.load(file)

qualified = [
    movie for movie in bridges
    if movie["bridge_score"] >= 0.15
    and movie["supporting_count"] >= 2
]

print("\nQUALIFIED TASTE BRIDGE CANDIDATES")
print("=================================")
print("Total:", len(qualified))

for movie in qualified:

    print(f"\n{movie['title']}")
    print("Score:", movie["bridge_score"])
    print("Supporting groups:", movie["supporting_count"])
    print("Opposing groups:", movie["opposing_count"])

    print("Supporting movies:")
    for evidence in movie["supporting_evidence"]:
        print(
            f"  + {evidence['movie']} "
            f"| similarity={evidence['similarity']} "
            f"| signal={evidence['preference_signal']}"
        )

    print("Opposing movies:")
    for evidence in movie["opposing_evidence"]:
        print(
            f"  - {evidence['movie']} "
            f"| similarity={evidence['similarity']} "
            f"| signal={evidence['preference_signal']}"
        )

FEATURE_WEIGHTS = {
    "genres": 0.25,
    "directors": 0.25,
    "cast": 0.15,
    "keywords": 0.35
}

print("\nFEATURE CONTRIBUTION AUDIT")
print("===========================")

for movie in qualified:

    print(f"\n{movie['title']}")

    for evidence in movie["supporting_evidence"][:3]:

        breakdown = evidence["breakdown"]

        contributions = {
            category: round(
                breakdown.get(category, 0) * weight, 4
            )
            for category, weight in FEATURE_WEIGHTS.items()
        }

        dominant = max(
            contributions,
            key=contributions.get
        )

        print(f"  Evidence: {evidence['movie']}")
        print("  Contributions:", contributions)
        print("  Dominant feature:", dominant)
