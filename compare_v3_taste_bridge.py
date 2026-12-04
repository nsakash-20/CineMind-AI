
import json
from pathlib import Path

DATA_DIR = Path("data/processed")

with open(DATA_DIR / "recommendations_v3.json", "r", encoding="utf-8") as f:
    v3 = json.load(f)

with open(DATA_DIR / "discovery_recommendations_v3.json", "r", encoding="utf-8") as f:
    discovery = json.load(f)

with open(DATA_DIR / "taste_bridge_recommendations.json", "r", encoding="utf-8") as f:
    bridges = json.load(f)


def get_ids(movies):
    return {
        str(movie.get("tmdb_id"))
        for movie in movies
        if movie.get("tmdb_id") is not None
    }


v3_ids = get_ids(v3)
discovery_ids = get_ids(discovery)
bridge_ids = get_ids(bridges)

print("\nCINEMIND AI - RECOMMENDATION OVERLAP")
print("====================================")

print("V3 personalized:", len(v3_ids))
print("V3 discovery:", len(discovery_ids))
print("Taste Bridge:", len(bridge_ids))

print("\nOVERLAP")
print("-------")
print("V3 personalized + Bridge:", len(v3_ids & bridge_ids))
print("V3 discovery + Bridge:", len(discovery_ids & bridge_ids))

print("\nUNIQUE BRIDGE CANDIDATES")
print("-----------------------")
print(len(bridge_ids - v3_ids - discovery_ids))

print("\nV3 PERSONALIZED NOT IN BRIDGE")
print("-----------------------------")
print(len(v3_ids - bridge_ids))

print("\nBRIDGE NOT IN V3 PERSONALIZED")
print("-----------------------------")
print(len(bridge_ids - v3_ids))

print("\nTASTE BRIDGE SCORE DISTRIBUTION")
print("================================")

scores = [movie["bridge_score"] for movie in bridges]

print("Highest score:", max(scores))
print("Lowest score:", min(scores))
print("Average score:", round(sum(scores) / len(scores), 4))

for threshold in [0.05, 0.10, 0.15, 0.20, 0.25]:
    count = sum(
        1 for movie in bridges
        if movie["bridge_score"] >= threshold
        and movie["supporting_count"] >= 2
    )

    print(
        f"Score >= {threshold:.2f}, "
        f"at least 2 supporting groups: {count}"
    )

print("\nTOP 10 BRIDGE SCORES")
print("--------------------")

for movie in bridges[:10]:
    print(
        movie["title"],
        "|", movie["bridge_score"],
        "| Support:", movie["supporting_count"],
        "| Oppose:", movie["opposing_count"]
    )
