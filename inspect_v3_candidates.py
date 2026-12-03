import json
from pathlib import Path

DATA = Path("data/processed")

with open(DATA / "recommendations_v3.json", encoding="utf-8") as f:
    movies = json.load(f)

for movie in movies:
    print("\n" + "=" * 65)
    print(movie["title"])

    print("Final score:", movie["score"])
    print("Relevance:", movie["relevance"])
    print("Evidence coverage:", movie["evidence_coverage"])
    print("Novelty:", movie["novelty"])
    print("Popularity:", movie["popularity_score"])

    print("\nScore breakdown:")
    for category, score in movie["score_breakdown"].items():
        print(f"  {category}: {score}")

    print("\nMovie metadata:")
    for category in ["genres", "directors", "cast", "keywords"]:
        print(f"  {category}: {movie.get(category, [])}")

    print("\nPositive matches:", movie["positive_matches"])
    print("Negative matches:", movie["negative_matches"])
