
import json
from pathlib import Path
from src.recommendation.taste_bridge_v2 import normalize_features

DATA_DIR = Path("data/processed")

FILES = {
    "Baseline": DATA_DIR / "taste_bridge_recommendations.json",
    "V2 Cleaned": DATA_DIR / "taste_bridge_recommendations_v2.json"
}

CATEGORIES = ["genres", "directors", "cast", "keywords"]

TARGETS = [
    "Oppenheimer",
    "Memento",
    "Up",
    "Arrival",
    "Once Upon a Time in... Hollywood",
    "The Intouchables",
    "Inside Out",
    "Toy Story 5",
    "Zootopia",
    "Django Unchained"
]


def load_features():
    path = DATA_DIR / "movie_features_v3.json"

    with open(path, "r", encoding="utf-8") as file:
        movies = json.load(file)

    return {
        str(movie["tmdb_id"]): movie
        for movie in movies
    }


def load_recommendations(path):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def normalize(category, values, version):

    if version == "V2 Cleaned":
        return set(normalize_features(category, values))

    return {
        str(value).strip().lower()
        for value in values
        if str(value).strip()
    }


def show_overlap(candidate, history, version):
    print(f"\n  History movie: {history.get('movie')}")

    history_id = str(history.get("tmdb_id"))
    history_movie = history_features.get(history_id)

    candidate_id = str(candidate.get("tmdb_id"))
    candidate_movie = candidate_features.get(candidate_id)

    if not history_movie or not candidate_movie:
        print("  Feature metadata unavailable")
        return

    for category in CATEGORIES:

        history_values = normalize(
            category,
            history_movie.get(category, []),
            version
        )

        candidate_values = normalize(
            category,
            candidate_movie.get(category, []),
            version
        )

        overlap = sorted(history_values & candidate_values)

        print(f"    {category}: {', '.join(overlap) if overlap else 'No overlap'}")


history_features = load_features()

candidate_path = DATA_DIR / "candidate_metadata.json"

with open(candidate_path, "r", encoding="utf-8") as file:
    candidate_data = json.load(file)

candidate_features = {
    str(key): value
    for key, value in candidate_data.items()
}

datasets = {
    name: load_recommendations(path)
    for name, path in FILES.items()
}

print("\nTASTE BRIDGE - FEATURE OVERLAP AUDIT")
print("=" * 65)

for title in TARGETS:

    print(f"\n{'=' * 65}")
    print(f"CANDIDATE: {title}")
    print("=" * 65)

    for version, movies in datasets.items():

        candidate = next(
            (m for m in movies if m.get("title") == title),
            None
        )

        print(f"\n[{version}]")

        if not candidate:
            print("Candidate not found")
            continue

        evidence = candidate.get("supporting_evidence", [])

        if not evidence:
            print("No supporting evidence")
            continue

        for history in evidence:
            show_overlap(candidate, history, version)

print("\nAUDIT COMPLETE")
