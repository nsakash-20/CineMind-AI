
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "processed"

TASTE_FILE = DATA / "taste_dna.json"
CANDIDATE_FILE = DATA / "candidate_metadata.json"

OUTPUT_FILE = DATA / "recommendations.json"

# Contribution of each taste dimension
WEIGHTS = {
    "genres": 0.35,
    "directors": 0.25,
    "cast": 0.15,
    "keywords": 0.25
}

TOP_N = 10
DIVERSITY_PENALTY = 0.12

def load_json(path):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)

def normalize_feature_score(score, confidence):
    """
    Convert preference score from [-1, 1] to [0, 1].
    Confidence reduces the influence of weak evidence.
    """
    adjusted = score * confidence
    return max(0.0, min(1.0, (adjusted + 1.0) / 2.0))

def calculate_category_score(features, profile):
    """
    Calculate affinity for one category.
    Unknown features are not treated as negative preferences.
    """

    matched_scores = []

    for feature in set(features or []):
        preference = profile.get(feature)

        if not preference:
            continue

        score = preference.get("score", 0.0)
        confidence = preference.get("confidence", 0.0)

        matched_scores.append(
            normalize_feature_score(score, confidence)
        )

    if not matched_scores:
        return 0.5, []

    return (
        sum(matched_scores) / len(matched_scores),
        matched_scores
    )

def calculate_popularity_score(movie, max_popularity):
    popularity = max(0.0, movie.get("popularity") or 0.0)

    if max_popularity <= 0:
        return 0.0

    return min(
        1.0,
        math.log1p(popularity) / math.log1p(max_popularity)
    )

def calculate_novelty(movie, taste_profile):
    """
    Higher novelty means more candidate features are unfamiliar
    to the existing Taste DNA profile.
    """

    total_features = 0
    known_features = 0

    for category in WEIGHTS:
        features = set(movie.get(category, []) or [])
        profile = taste_profile.get(category, {})

        for feature in features:
            total_features += 1

            if feature in profile:
                known_features += 1

    if total_features == 0:
        return 0.5

    return 1.0 - (known_features / total_features)

def calculate_similarity(movie_a, movie_b):
    """
    Genre Jaccard similarity for diversity selection.
    """

    genres_a = set(movie_a.get("genres", []))
    genres_b = set(movie_b.get("genres", []))

    union = genres_a | genres_b

    if not union:
        return 0.0

    return len(genres_a & genres_b) / len(union)

def score_movie(movie, taste_profile, max_popularity):

    breakdown = {}
    matched_features = {}

    for category, weight in WEIGHTS.items():

        score, _ = calculate_category_score(
            movie.get(category, []),
            taste_profile.get(category, {})
        )

        breakdown[category] = round(score, 4)

        # Record features with positive known preferences
        matched = []

        for feature in set(movie.get(category, []) or []):
            preference = taste_profile.get(category, {}).get(feature)

            if preference and preference.get("score", 0) > 0:
                matched.append(feature)

        matched_features[category] = matched

    relevance = sum(
        breakdown[category] * weight
        for category, weight in WEIGHTS.items()
    )

    novelty = calculate_novelty(movie, taste_profile)

    popularity = calculate_popularity_score(
        movie,
        max_popularity
    )

    final_score = (
        0.75 * relevance
        + 0.15 * novelty
        + 0.10 * popularity
    )

    return {
        **movie,
        "score": round(final_score, 4),
        "relevance": round(relevance, 4),
        "novelty": round(novelty, 4),
        "popularity_score": round(popularity, 4),
        "score_breakdown": breakdown,
        "matched_features": matched_features
    }

def select_diverse_movies(ranked_movies, top_n):

    selected = []
    remaining = ranked_movies.copy()

    while remaining and len(selected) < top_n:

        best_movie = None
        best_adjusted_score = float("-inf")

        for movie in remaining:

            similarity_penalty = 0.0

            if selected:
                similarity_penalty = max(
                    calculate_similarity(movie, chosen)
                    for chosen in selected
                )

            adjusted_score = (
                movie["score"]
                - DIVERSITY_PENALTY * similarity_penalty
            )

            if adjusted_score > best_adjusted_score:
                best_adjusted_score = adjusted_score
                best_movie = movie

        best_movie["diversity_adjusted_score"] = round(
            best_adjusted_score, 4
        )

        selected.append(best_movie)
        remaining.remove(best_movie)

    return selected

def main():

    taste_data = load_json(TASTE_FILE)
    candidates = load_json(CANDIDATE_FILE)

    taste_profile = taste_data["taste_profile"]

    # Use successfully enriched candidates only
    candidates = [
        movie for movie in candidates.values()
        if movie.get("metadata_status") == "enriched"
    ]

    max_popularity = max(
        (movie.get("popularity") or 0 for movie in candidates),
        default=0
    )

    print("Candidates available:", len(candidates))

    scored_movies = [
        score_movie(movie, taste_profile, max_popularity)
        for movie in candidates
    ]

    scored_movies.sort(
        key=lambda movie: movie["score"],
        reverse=True
    )

    recommendations = select_diverse_movies(
        scored_movies,
        TOP_N
    )

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(
            recommendations,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\n" + "=" * 55)
    print("CINEMIND AI - TOP RECOMMENDATIONS")
    print("=" * 55)

    for index, movie in enumerate(recommendations, start=1):

        print(f"\n{index}. {movie['title']}")
        print("   Release:", movie.get("release_date"))
        print("   Final score:", movie["score"])
        print("   Relevance:", movie["relevance"])
        print("   Novelty:", movie["novelty"])

        print("   Matching taste signals:")

        for category, features in movie["matched_features"].items():
            if features:
                print(f"      {category}: {', '.join(features[:4])}")

    print("\nSaved:", OUTPUT_FILE)

if __name__ == "__main__":
    main()
