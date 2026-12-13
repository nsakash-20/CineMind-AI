import re
import json
import math
from pathlib import Path


# ==========================================
# PATHS
# ==========================================

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data" / "processed"


# ==========================================
# FEATURE WEIGHTS
# ==========================================

MIN_BRIDGE_SIMILARITY = 0.10
FEATURE_WEIGHTS = {
    "genres": 0.25,
    "directors": 0.25,
    "cast": 0.15,
    "keywords": 0.35
}
KEYWORD_IDF_WEIGHTS = {}
KEYWORD_PREFERENCE_WEIGHTS = {}

# ==========================================
# FEATURE NORMALIZATION
# ==========================================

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

def is_metadata_noise(feature):
    if re.fullmatch(r"(18|19|20)\d{2}s", feature):
        return True

    return feature in {
        "los angeles",
        "los angeles, california",
        "san francisco, california",
        "new york city",
        "paris, france",
        "marvel cinematic universe (mcu)",
        "dc extended universe (dceu)",
    }


def normalize_features(category, features):
    cleaned = set()

    for raw_feature in features:
        feature = str(raw_feature).strip().lower()

        if not feature:
            continue

        if category == "keywords":
            if len(feature) < 4:
                continue

            if feature in GENERIC_KEYWORDS:
                continue

            if is_metadata_noise(feature):
                continue

        cleaned.add(feature)

    return cleaned

# ==========================================
# KEYWORD FREQUENCY WEIGHTING
# ==========================================

def calculate_keyword_idf(history_movies, candidates):

    document_frequency = {}

    all_movies = history_movies + list(candidates.values())

    total_documents = len(all_movies)

    for movie in all_movies:

        keywords = normalize_features(
            "keywords",
            movie.get("keywords", [])
        )

        for keyword in keywords:
            document_frequency[keyword] = (
                document_frequency.get(keyword, 0) + 1
            )

    idf_weights = {}

    for keyword, frequency in document_frequency.items():

        idf = math.log(
            (total_documents + 1) / (frequency + 1)
        ) + 1

        idf_weights[keyword] = idf

    print("\nKEYWORD IDF WEIGHTS GENERATED")
    print("================================")
    print("Documents:", total_documents)
    print("Unique keywords:", len(idf_weights))

    return idf_weights

def calculate_keyword_preference(history_movies, alpha=2, confidence_strength=5):
    keyword_counts = {}

    for movie in history_movies:
        preference = movie.get("preference_signal", 0)

        for keyword in normalize_features("keywords", movie.get("keywords", [])):
            if keyword not in keyword_counts:
                keyword_counts[keyword] = {
                    "positive": 0,
                    "negative": 0
                }

            if preference > 0:
                keyword_counts[keyword]["positive"] += 1
            elif preference < 0:
                keyword_counts[keyword]["negative"] += 1

    preference_weights = {}

    for keyword, counts in keyword_counts.items():
        positive = counts["positive"]
        negative = counts["negative"]

        smoothed_rate = (
            (positive + alpha) /
            (positive + negative + 2 * alpha)
        )

        # Neutral preference (0.5) produces weight 1.0.
        evidence_count = positive + negative
        raw_weight = 2 * smoothed_rate

        confidence = evidence_count / (
            evidence_count + confidence_strength
        )

        preference_weights[keyword] = (
            1.0 + (raw_weight - 1.0) * confidence
        )

    return preference_weights

# ==========================================
# MOVIE SIMILARITY
# ==========================================

def calculate_similarity(movie_a, movie_b):

    breakdown = {}

    for category, weight in FEATURE_WEIGHTS.items():

        features_a = normalize_features(
            category, movie_a.get(category, [])
        )

        features_b = normalize_features(
            category, movie_b.get(category, [])
        )

        if not features_a or not features_b:
            similarity = 0.0

        else:
            common = features_a.intersection(features_b)
            total = features_a.union(features_b)

            if category == "keywords":

                common_weight = sum(
                    KEYWORD_IDF_WEIGHTS.get(keyword, 1.0)
                    * KEYWORD_PREFERENCE_WEIGHTS.get(keyword, 1.0)
                    for keyword in common
                )

                total_weight = sum(
                    KEYWORD_IDF_WEIGHTS.get(keyword, 1.0)
                    * KEYWORD_PREFERENCE_WEIGHTS.get(keyword, 1.0)
                    for keyword in total
                )

                similarity = (
                    common_weight / total_weight
                    if total_weight > 0 else 0.0
                )

            else:
                similarity = len(common) / len(total)
        breakdown[category]=similarity

    overall_score = sum(
        breakdown[category] * weight
        for category, weight in FEATURE_WEIGHTS.items()
    )

    return {
        "similarity": round(overall_score, 4),
        "breakdown": breakdown
    }


# ==========================================
# PREFERENCE WEIGHTING
# ==========================================

def calculate_preference_contribution(similarity, preference_signal):

    return round(similarity * preference_signal, 4)


def get_preference_label(contribution):

    if contribution > 0:
        return "supporting"

    if contribution < 0:
        return "opposing"

    return "neutral"


# ==========================================
# LOAD DATASETS
# ==========================================

def load_movie_data():

    history_file = DATA_DIR / "movie_features_v3.json"
    candidate_file = DATA_DIR / "candidate_metadata.json"

    if not history_file.exists():
        raise FileNotFoundError(
            f"History file not found: {history_file}"
        )

    if not candidate_file.exists():
        raise FileNotFoundError(
            f"Candidate file not found: {candidate_file}"
        )

    with open(history_file, "r", encoding="utf-8") as file:
        history_movies = json.load(file)

    with open(candidate_file, "r", encoding="utf-8") as file:
        candidates = json.load(file)

    print("\nCINEMIND AI - TASTE BRIDGE DATA")
    print("================================")
    print("History movies:", len(history_movies))
    print("Candidate movies:", len(candidates))

    return history_movies, candidates


def group_history_evidence(history_movies):

    groups = {}

    for movie in history_movies:

        signal = float(movie.get("preference_signal", 0.0))

        # Ignore neutral movies
        if signal == 0:
            continue

        collection_id = movie.get("collection_id")

        if collection_id is not None:
            group_key = f"franchise_{collection_id}"
        else:
            group_key = f"standalone_{movie.get('tmdb_id', movie.get('title'))}"

        if group_key not in groups:
            groups[group_key] = []

        groups[group_key].append(movie)

    return groups




def calculate_candidate_evidence(candidate, history_groups):

    supporting = []
    opposing = []

    for group_key, movies in history_groups.items():

        group_results = []

        for history_movie in movies:

            if candidate.get("tmdb_id") == history_movie.get("tmdb_id"):
                continue

            similarity_result = calculate_similarity(
                candidate,
                history_movie
            )

            similarity = similarity_result["similarity"]

            # Ignore weak similarities
            if similarity < MIN_BRIDGE_SIMILARITY:
                continue

            signal = float(
                history_movie.get("preference_signal", 0.0)
            )

            contribution = calculate_preference_contribution(
                similarity,
                signal
            )

            group_results.append({
                "movie": history_movie.get("title"),
                "tmdb_id": history_movie.get("tmdb_id"),
                "collection": history_movie.get("collection_name"),
                "similarity": similarity,
                "preference_signal": signal,
                "contribution": contribution,
                "breakdown": similarity_result["breakdown"]
            })

        if not group_results:
            continue

        strongest = max(
            group_results,
            key=lambda item: abs(item["contribution"])
        )

        if strongest["contribution"] > 0:
            supporting.append(strongest)

        elif strongest["contribution"] < 0:
            opposing.append(strongest)

    supporting.sort(
        key=lambda item: item["contribution"],
        reverse=True
    )

    opposing.sort(
        key=lambda item: item["contribution"]
    )

    return {
        "supporting_evidence": supporting,
        "opposing_evidence": opposing,
        "supporting_count": len(supporting),
        "opposing_count": len(opposing)
    }




def generate_taste_bridges(history_movies, candidates):

    history_groups = group_history_evidence(history_movies)

    # Identify movies already present in the user's history
    watched_ids = {
        str(movie.get("tmdb_id"))
        for movie in history_movies
        if movie.get("tmdb_id") is not None
    }

    results = []

    for candidate_id, candidate in candidates.items():

        candidate_id_value = candidate.get("tmdb_id", candidate_id)

        # Do not recommend movies already watched
        if str(candidate_id_value) in watched_ids:
            continue

        evidence = calculate_candidate_evidence(
            candidate,
            history_groups
        )

        supporting = evidence["supporting_evidence"]
        opposing = evidence["opposing_evidence"]

        # Use only the strongest evidence records for scoring
        top_support = supporting[:5]
        top_opposition = opposing[:3]

        selected_evidence = top_support + top_opposition

        if not selected_evidence:
            continue

        support_score = sum(
            item["contribution"] for item in top_support
        )

        opposition_score = sum(
            abs(item["contribution"]) for item in top_opposition
        )

        bridge_score = (
            support_score - opposition_score
        ) / len(selected_evidence)

        results.append({
            "tmdb_id": candidate_id_value,
            "title": candidate.get("title"),
            "bridge_score": round(bridge_score, 4),
            "supporting_count": len(supporting),
            "opposing_count": len(opposing),
            "supporting_evidence": supporting[:3],
            "opposing_evidence": opposing[:3]
        })

    results.sort(
        key=lambda item: item["bridge_score"],
        reverse=True
    )

    return results



# ==========================================
# TEST
# ==========================================

if __name__ == "__main__":

    history_movies, candidates = load_movie_data()

    KEYWORD_IDF_WEIGHTS = calculate_keyword_idf(
        history_movies,
        candidates
    )

    KEYWORD_PREFERENCE_WEIGHTS = calculate_keyword_preference(
        history_movies,
        confidence_strength=10
    )

    # KEYWORD PREFERENCE EVIDENCE AUDIT

    print("\nKEYWORD PREFERENCE EVIDENCE AUDIT")
    print("=" * 50)

    keyword_counts = {}

    for movie in history_movies:
        preference = movie.get("preference_signal", 0)

        for keyword in normalize_features(
            "keywords",
            movie.get("keywords", [])
        ):
            if keyword not in keyword_counts:
                keyword_counts[keyword] = {
                    "positive": 0,
                    "negative": 0
                }

            if preference > 0:
                keyword_counts[keyword]["positive"] += 1
            elif preference < 0:
                keyword_counts[keyword]["negative"] += 1

    ranked_keywords = sorted(
        KEYWORD_PREFERENCE_WEIGHTS.items(),
        key=lambda item: item[1],
        reverse=True
    )

    print("\nTOP 10 POSITIVE KEYWORDS")

    for keyword, weight in ranked_keywords[:10]:
        counts = keyword_counts[keyword]
        print(
            f"{keyword}: {weight:.3f} | "
            f"Positive: {counts['positive']} | "
            f"Negative: {counts['negative']}"
        )

    print("\nTOP 10 NEGATIVE KEYWORDS")

    for keyword, weight in ranked_keywords[-10:]:
        counts = keyword_counts[keyword]
        print(
            f"{keyword}: {weight:.3f} | "
            f"Positive: {counts['positive']} | "
            f"Negative: {counts['negative']}"
        )

    # SIMILARITY TEST

    movie_a = {
        "genres": ["Drama", "Thriller", "Mystery"],
        "directors": ["Christopher Nolan"],
        "cast": ["Leonardo DiCaprio", "Tom Hardy"],
        "keywords": ["dream", "memory", "crime"]
    }

    movie_b = {
        "genres": ["Drama", "Thriller", "Action"],
        "directors": ["Christopher Nolan"],
        "cast": ["Leonardo DiCaprio", "Joseph Gordon-Levitt"],
        "keywords": ["dream", "memory", "science fiction"]
    }

    result = calculate_similarity(movie_a, movie_b)

    print("\nSIMILARITY TEST")
    print("======================")
    print("Overall:", result["similarity"])
    print("Breakdown:", result["breakdown"])

    # GENERATE TASTE BRIDGES

    bridges = generate_taste_bridges(
        history_movies,
        candidates
    )

    print("\nTOP TASTE BRIDGE RECOMMENDATIONS")
    print("================================")

    for movie in bridges[:10]:
        print(
            f"\n{movie['title']} | "
            f"Score: {movie['bridge_score']}"
        )

        print(
            f"Supporting: {movie['supporting_count']} | "
            f"Opposing: {movie['opposing_count']}"
        )

        for evidence in movie["supporting_evidence"][:2]:
            print(
                f"  + Similar to: {evidence['movie']} "
                f"({evidence['contribution']})"
            )

        for evidence in movie["opposing_evidence"][:2]:
            print(
                f"  - Similar to: {evidence['movie']} "
                f"({evidence['contribution']})"
            )

    # SAVE RESULTS

    output_file = DATA_DIR / "taste_bridge_recommendations_v2_4_c.json"

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(bridges, file, indent=4, ensure_ascii=False)

    print("\nTASTE BRIDGE REPORT")
    print("======================")
    print("Candidates evaluated:", len(bridges))
    print(
        "Candidates with opposing evidence:",
        sum(1 for movie in bridges if movie["opposing_count"] > 0)
    )
    print("Saved to:", output_file)
