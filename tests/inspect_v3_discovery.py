import json
from pathlib import Path

DATA = Path("data/processed")

with open(DATA / "discovery_recommendations_v3.json", encoding="utf-8") as f:
    discovery = json.load(f)

discovery.sort(
    key=lambda movie: movie["score"],
    reverse=True
)

print("\nTOP 15 DISCOVERY RECOMMENDATIONS")
print("=" * 60)

for i, movie in enumerate(discovery[:15], 1):
    print(f"\n{i}. {movie['title']}")
    print(f"   Score: {movie['score']:.4f}")
    print(f"   Relevance: {movie['relevance']:.4f}")
    print(f"   Novelty: {movie['novelty']:.4f}")
    print(f"   Popularity score: {movie['popularity_score']:.4f}")
    print(f"   Positive matches: {movie['positive_match_count']}")
