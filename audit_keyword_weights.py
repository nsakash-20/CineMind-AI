
import json
import math
from pathlib import Path

from src.recommendation.taste_bridge_v2 import normalize_features


DATA_DIR = Path("data/processed")

HISTORY_FILE = DATA_DIR / "movie_features_v3.json"
CANDIDATE_FILE = DATA_DIR / "candidate_metadata.json"

AUDIT_KEYWORDS = [
    "superhero",
    "3d animation",
    "villain",
    "revenge",
    "friendship",
    "psychological thriller"
]


with open(HISTORY_FILE, "r", encoding="utf-8") as file:
    history_movies = json.load(file)

with open(CANDIDATE_FILE, "r", encoding="utf-8") as file:
    candidates = json.load(file)


all_movies = history_movies + list(candidates.values())

total_documents = len(all_movies)

document_frequency = {}

for movie in all_movies:

    keywords = normalize_features(
        "keywords",
        movie.get("keywords", [])
    )

    for keyword in keywords:
        document_frequency[keyword] = (
            document_frequency.get(keyword, 0) + 1
        )


print("\nCINEMIND AI - KEYWORD WEIGHTING AUDIT")
print("=" * 65)

print("History movies:", len(history_movies))
print("Candidate movies:", len(candidates))
print("Total documents:", total_documents)

print("\nKEYWORD COMPARISON")
print("=" * 65)

print(
    f"{'Keyword':25}"
    f"{'History':>10}"
    f"{'Candidates':>12}"
    f"{'IDF':>10}"
)

for keyword in AUDIT_KEYWORDS:

    history_count = sum(
        keyword in normalize_features("keywords", movie.get("keywords", []))
        for movie in history_movies
    )

    candidate_count = sum(
        keyword in normalize_features("keywords", movie.get("keywords", []))
        for movie in candidates.values()
    )

    frequency = document_frequency.get(keyword, 0)

    idf = math.log(
        (total_documents + 1) / (frequency + 1)
    ) + 1

    print(
        f"{keyword:25}"
        f"{history_count:>10}"
        f"{candidate_count:>12}"
        f"{idf:>10.4f}"
    )

print("\nAUDIT COMPLETE")

