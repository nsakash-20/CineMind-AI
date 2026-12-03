
import json
import math
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "processed"

TASTE_FILE = DATA / "taste_dna_v3.json"
CANDIDATE_FILE = DATA / "candidate_metadata.json"
OUTPUT_FILE = DATA / "recommendations_v3.json"
DISCOVERY_OUTPUT_FILE = DATA / "discovery_recommendations_v3.json"

WEIGHTS = {
    "genres": 0.35,
    "directors": 0.25,
    "cast": 0.15,
    "keywords": 0.25
}

MIN_EVIDENCE = {
    "genres": 3,
    "directors": 3,
    "cast": 3,
    "keywords": 4
}



GENERIC_KEYWORDS = {
    "duringcreditsstinger",
    "aftercreditsstinger",
    "woman director",
    "independent film",
    "sequel",
    "prequel",
    "based on novel or book",
    "based on comic",
    "based on true story",
    "based on video game",
    "based on young adult novel",
    "bold",
    "awestruck",
    "absurd",
    "admiring",
    "cheerful",
    "lighthearted",
    "dramatic",
    "appreciative",
    "los angeles",
    "los angeles, california",
    "san francisco, california",
    "new york city",
    "paris, france",
}



TOP_N = 10
DIVERSITY_PENALTY = 0.12

def is_metadata_noise(feature):

    feature = feature.lower().strip()

    # Remove decade labels: 1940s, 1980s, 2000s
    if re.fullmatch(r"(18|19|20)\d{2}s", feature):
        return True

    # Remove known location metadata
    location_keywords = {
        "new york city",
        "los angeles",
        "los angeles, california",
        "san francisco, california",
        "paris, france"
    }

    if feature in location_keywords:
        return True

    # Remove franchise identifiers
    franchise_keywords = {
        "marvel cinematic universe (mcu)",
        "dc extended universe (dceu)"
    }

    if feature in franchise_keywords:
        return True

    return False

def load_json(path):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def normalize_feature(feature):
    return str(feature).strip().lower()


def is_valid_feature(category, feature):

    feature = feature.lower().strip()

    if not feature:
        return False

    if category == "keywords":

        if len(feature) < 4:
            return False

        if feature in GENERIC_KEYWORDS:
            return False

        if is_metadata_noise(feature):
            return False

    return True


def build_profile_index(taste_profile):

    index = {}

    for category in WEIGHTS:

        index[category] = {}

        for feature, details in taste_profile.get(
            category, {}
        ).items():

            if not is_valid_feature(category, feature):
                continue

            if details.get("evidence_count", 0) < MIN_EVIDENCE[category]:
                continue

            index[category][normalize_feature(feature)] = {
                **details,
                "original_name": feature
            }

    return index

def calculate_category_score(
    category,
    movie_features,
    profile_index
):

    matched = []

    for feature in set(movie_features or []):

        if not is_valid_feature(category, feature):
            continue

        normalized = normalize_feature(feature)

        preference = profile_index[category].get(normalized)

        if preference is None:
            continue

        score = preference.get("score", 0.0)
        confidence = preference.get("confidence", 0.0)

        # Confidence-adjusted preference in range [0, 1]
        affinity = score

        matched.append({
            "name": preference["original_name"],
            "score": round(score, 3),
            "confidence": round(confidence, 3),
            "evidence_count": preference["evidence_count"],
            "affinity": round(affinity, 4)
        })

    if not matched:
        return 0.5, []

    # More reliable features receive greater influence
    total_confidence = sum(
        item["confidence"] for item in matched
    )

    if total_confidence == 0:
        return 0.5, []

    category_score = sum(
        item["affinity"] * item["confidence"]
        for item in matched
    ) / total_confidence

    return category_score, matched


def calculate_novelty(movie, profile_index):

    total_features = 0
    unknown_features = 0

    for category in WEIGHTS:

        features = set(movie.get(category, []) or [])

        for feature in features:

            if not is_valid_feature(category, feature):
                continue

            total_features += 1

            if normalize_feature(feature) not in profile_index[category]:
                unknown_features += 1

    if total_features == 0:
        return 0.0

    return unknown_features / total_features


def calculate_popularity(movie, max_popularity):

    popularity = max(0, movie.get("popularity") or 0)

    if max_popularity <= 0:
        return 0.0

    return min(
        1.0,
        math.log1p(popularity) / math.log1p(max_popularity)
    )


def score_movie(movie, profile_index, max_popularity):

    breakdown = {}
    matched_features = {}
    coverage = 0.0

    for category, weight in WEIGHTS.items():

        score, matches = calculate_category_score(
            category,
            movie.get(category, []),
            profile_index
        )

        breakdown[category] = round(score, 4)
        matched_features[category] = matches

        if matches:
            coverage += weight

    # Weighted category relevance
    raw_relevance = sum(
        breakdown[category] * weight
        for category, weight in WEIGHTS.items()
    )

    # Avoid pretending that unknown features are evidence
    personalized_relevance = (
        0.5 + (raw_relevance - 0.5) * coverage
    )

    novelty = calculate_novelty(movie, profile_index)

    popularity = calculate_popularity(
        movie,
        max_popularity
    )

    final_score = (
        0.85 * personalized_relevance
        + 0.05 * novelty
        + 0.10 * popularity
    )

    
    positive_matches = {}
    negative_matches = {}

    for category, matches in matched_features.items():

        # Strongest positive signals first
        positive = [
            item for item in matches
            if (item["score"] - 0.5) * item["confidence"] > 0.10
        ]

        positive.sort(
            key=lambda item: (item["score"] - 0.5) * 2 * item["confidence"],
            reverse=True
        )

        # Strongest negative signals first
        negative = [
            item for item in matches
            if (item["score"] - 0.5) * item["confidence"] < -0.10
        ]

        negative.sort(
            key=lambda item: (item["score"] - 0.5) * 2 * item["confidence"]
        )

        positive_matches[category] = [
            item["name"] for item in positive[:5]
        ]

        negative_matches[category] = [
            item["name"] for item in negative[:5]
        ]
        positive_match_count = sum(
            len(features)
            for features in positive_matches.values()
        )

        negative_match_count = sum(
            len(features)
            for features in negative_matches.values()
        )


    return {
        **movie,
        "score": round(final_score, 4),
        "relevance": round(personalized_relevance, 4),
        "raw_relevance": round(raw_relevance, 4),
        "evidence_coverage": round(coverage, 4),
        "novelty": round(novelty, 4),
        "popularity_score": round(popularity, 4),
        "score_breakdown": breakdown,
        "matched_features": matched_features,
        "positive_matches": positive_matches,
        "negative_matches": negative_matches,
        "positive_match_count": positive_match_count,
        "negative_match_count": negative_match_count,
        "recommendation_type": (
            "personalized"
            if positive_match_count > 0
            else "discovery"
        ),
    }


def keyword_similarity(movie_a, movie_b):

    keywords_a = {
        normalize_feature(k)
        for k in movie_a.get("keywords", [])
        if is_valid_feature("keywords", k)
    }

    keywords_b = {
        normalize_feature(k)
        for k in movie_b.get("keywords", [])
        if is_valid_feature("keywords", k)
    }

    union = keywords_a | keywords_b

    if not union:
        return 0.0

    return len(keywords_a & keywords_b) / len(union)


def genre_similarity(movie_a, movie_b):

    genres_a = set(movie_a.get("genres", []))
    genres_b = set(movie_b.get("genres", []))

    union = genres_a | genres_b

    if not union:
        return 0.0

    return len(genres_a & genres_b) / len(union)


def calculate_similarity(movie_a, movie_b):

    genre_score = genre_similarity(movie_a, movie_b)
    keyword_score = keyword_similarity(movie_a, movie_b)

    return (
        0.65 * genre_score
        + 0.35 * keyword_score
    )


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

            penalty = DIVERSITY_PENALTY * similarity_penalty

            adjusted_score = movie["score"] - penalty

            if adjusted_score > best_adjusted_score:

                best_adjusted_score = adjusted_score
                best_movie = movie
                best_penalty = penalty

        best_movie["diversity_penalty"] = round(best_penalty, 4)

        best_movie["ranking_score"] = round(
            best_adjusted_score, 4
        )

        selected.append(best_movie)
        remaining.remove(best_movie)

    return selected


def main():

    taste_data = load_json(TASTE_FILE)
    candidate_data = load_json(CANDIDATE_FILE)

    profile_index = build_profile_index(
        taste_data["taste_profile"]
    )

    print("\nTRUSTED KEYWORD AUDIT")
    print("=" * 55)

    for keyword, details in sorted(
        profile_index["keywords"].items(),
        key=lambda item: (
            item[1]["score"] * item[1]["confidence"]
        ),
        reverse=True
    ):
        print(
            f"{keyword}: "
            f"score={details['score']:.3f}, "
            f"evidence={details['evidence_count']}"
        )

    candidates = [
        movie
        for movie in candidate_data.values()
        if movie.get("metadata_status") == "enriched"
    ]

    max_popularity = max(
        (movie.get("popularity") or 0 for movie in candidates),
        default=0
    )

    print("CINEMIND AI - RECOMMENDATION ENGINE V3")
    print("=" * 55)

    print("Available candidates:", len(candidates))

    for category in WEIGHTS:
        print(
            f"Trusted {category}:",
            len(profile_index[category])
        )

    scored_movies = [
        score_movie(movie, profile_index, max_popularity)
        for movie in candidates
    ]

    personalized_movies = [
        movie for movie in scored_movies
        if movie["positive_match_count"] > 0
    ]

    discovery_movies = [
        movie for movie in scored_movies
        if movie["positive_match_count"] == 0
    ]

    personalized_movies.sort(
        key=lambda movie: movie["score"],
        reverse=True
    )

    discovery_movies.sort(
        key=lambda movie: movie["score"],
        reverse=True
    )

    print("\nPersonalized candidates:", len(personalized_movies))
    print("Discovery candidates:", len(discovery_movies))

    recommendations = select_diverse_movies(
        personalized_movies,
        TOP_N
    )

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(
            recommendations,
            file,
            indent=4,
            ensure_ascii=False
        )

    with open(DISCOVERY_OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(
            discovery_movies,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\nTOP 10 PERSONALIZED RECOMMENDATIONS")
    print("=" * 55)

    for index, movie in enumerate(recommendations, start=1):

        print(f"\n{index}. {movie['title']}")

        print("   Ranking score:", movie["ranking_score"])
        print("   Relevance:", movie["relevance"])
        print("   Evidence coverage:", movie["evidence_coverage"])
        print("   Novelty:", movie["novelty"])

        print("   Positive matches:")

        for category, features in movie["positive_matches"].items():
            if features:
                print(f"      {category}: {', '.join(features)}")

        print("   Negative matches:")

        for category, features in movie["negative_matches"].items():
            if features:
                print(f"      {category}: {', '.join(features)}")

    print("\nSaved:", OUTPUT_FILE)
    print("Discovery candidates saved:", DISCOVERY_OUTPUT_FILE)

if __name__ == "__main__":
    main()
