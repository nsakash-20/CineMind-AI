import json
from pathlib import Path
from collections import Counter

from src.recommendation.taste_bridge_v2 import normalize_features

DATA_DIR = Path("data/processed")

HISTORY_FILE = DATA_DIR / "movie_features_v3.json"
CANDIDATE_FILE = DATA_DIR / "candidate_metadata.json"


def load_json(path):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


history = load_json(HISTORY_FILE)
candidates = load_json(CANDIDATE_FILE)

history_frequency = Counter()
candidate_frequency = Counter()


def count_keywords(movies, counter, is_candidate=False):

    for movie in movies:

        keywords = normalize_features(
            "keywords",
            movie.get("keywords", [])
        )

        # Count each keyword once per movie
        counter.update(set(keywords))


count_keywords(history, history_frequency)

count_keywords(
    candidates.values(),
    candidate_frequency,
    is_candidate=True
)


print("\nTASTE BRIDGE - KEYWORD FREQUENCY AUDIT")
print("=" * 65)

print(f"History movies: {len(history)}")
print(f"Candidate movies: {len(candidates)}")

print("\nTOP 30 HISTORY KEYWORDS")
print("-" * 65)

for keyword, count in history_frequency.most_common(30):

    percentage = count / len(history) * 100

    print(
        f"{keyword:<30} "
        f"{count:>4} movies "
        f"({percentage:.1f}%)"
    )


print("\nTOP 30 CANDIDATE KEYWORDS")
print("-" * 65)

for keyword, count in candidate_frequency.most_common(30):

    percentage = count / len(candidates) * 100

    print(
        f"{keyword:<30} "
        f"{count:>4} movies "
        f"({percentage:.1f}%)"
    )


print("\nPOTENTIALLY COMMON KEYWORDS")
print("-" * 65)

all_keywords = (
    set(history_frequency)
    | set(candidate_frequency)
)

common_keywords = []

for keyword in all_keywords:

    history_count = history_frequency[keyword]
    candidate_count = candidate_frequency[keyword]

    history_pct = history_count / len(history) * 100
    candidate_pct = candidate_count / len(candidates) * 100

    if history_pct >= 10 or candidate_pct >= 10:

        common_keywords.append((
            keyword,
            history_count,
            history_pct,
            candidate_count,
            candidate_pct
        ))


common_keywords.sort(
    key=lambda item: max(item[2], item[4]),
    reverse=True
)

for keyword, hc, hp, cc, cp in common_keywords:

    print(
        f"{keyword:<30} "
        f"History: {hc:>3} ({hp:5.1f}%) | "
        f"Candidates: {cc:>3} ({cp:5.1f}%)"
    )


print("\nAUDIT COMPLETE")
