import json
from pathlib import Path
from collections import defaultdict

from src.recommendation.taste_bridge_v2 import normalize_features

DATA_FILE = Path("data/processed/movie_features_v3.json")

with open(DATA_FILE, "r", encoding="utf-8") as file:
    movies = json.load(file)

keyword_stats = defaultdict(
    lambda: {"positive": 0, "negative": 0, "neutral": 0}
)

for movie in movies:

    signal = float(movie.get("preference_signal", 0.0))

    keywords = normalize_features(
        "keywords",
        movie.get("keywords", [])
    )

    for keyword in keywords:

        if signal > 0:
            keyword_stats[keyword]["positive"] += 1

        elif signal < 0:
            keyword_stats[keyword]["negative"] += 1

        else:
            keyword_stats[keyword]["neutral"] += 1


selected = [
    "superhero",
    "3d animation",
    "villain",
    "revenge",
    "friendship",
    "psychological thriller"
]

print("\nKEYWORD PREFERENCE AUDIT")
print("=" * 70)

for keyword in selected:

    stats = keyword_stats[keyword]

    total = sum(stats.values())

    positive_rate = (
        stats["positive"] / total
        if total else 0
    )

    print(f"\n{keyword}")
    print("Positive:", stats["positive"])
    print("Negative:", stats["negative"])
    print("Neutral:", stats["neutral"])
    print(f"Positive rate: {positive_rate:.3f}")

print("\nAUDIT COMPLETE")
