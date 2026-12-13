import json
import random
import sys
import math
import statistics
from pathlib import Path

# Add project root to Python path
PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from src.recommendation import taste_bridge_v2_5 as bridge


# ==========================================
# EVALUATION CONFIGURATION
# ==========================================

DATA_DIR = PROJECT_ROOT / "data" / "processed"

TEST_SIZE = 0.20
RANDOM_SEEDS = [42,21,7,100,2026]
TOP_K = 10

MIN_RELEVANT_RATING = 4.0

RELEVANCE_GRADES = {
    5.0: 3,
    4.5: 2,
    4.0: 2,
    3.5: 1
}

# ==========================================
# LOAD DATA AND CREATE HOLDOUT SPLIT
# ==========================================

def load_evaluation_data():

    history_file = DATA_DIR / "movie_features_v3.json"
    candidate_file = DATA_DIR / "candidate_metadata.json"

    with open(history_file, "r", encoding="utf-8") as file:
        history_movies = json.load(file)

    with open(candidate_file, "r", encoding="utf-8") as file:
        candidates = json.load(file)

    return history_movies, candidates


def create_holdout_split(history_movies, candidates, seed):

    # Only movies with actual ratings can be evaluated.
    rated_movies = [
        movie for movie in history_movies
        if movie.get("rating") is not None
    ]

    rng=random.Random(seed)

    test_count = max(1, round(len(rated_movies) * TEST_SIZE))

    test_movies = rng.sample(rated_movies, test_count)

    test_ids = {
        str(movie["tmdb_id"])
        for movie in test_movies
    }

    # Remove test movies from training history.
    train_history = [
        movie for movie in history_movies
        if str(movie.get("tmdb_id")) not in test_ids
    ]

    # Add held-out movies to the candidate pool.
    evaluation_candidates = candidates.copy()

    for movie in test_movies:
        evaluation_candidates[str(movie["tmdb_id"])] = movie

    print("\nHOLDOUT SPLIT")
    print("==============================")
    print("Original history:", len(history_movies))
    print("Training history:", len(train_history))
    print("Test movies:", len(test_movies))
    print("Evaluation candidates:", len(evaluation_candidates))

    return train_history, test_movies, evaluation_candidates

# ==========================================
# RELEVANCE AND EVALUATION METRICS
# ==========================================

def get_relevance(movie):

    rating = movie.get("rating")

    if rating is None:
        return 0

    return RELEVANCE_GRADES.get(float(rating), 0)


def precision_at_k(recommended, relevant_ids, k=TOP_K):

    top_k = recommended[:k]

    if not top_k:
        return 0.0

    relevant_count = sum(
        1 for movie in top_k
        if str(movie["tmdb_id"]) in relevant_ids
    )

    return relevant_count / k


def recall_at_k(recommended, relevant_ids, k=TOP_K):

    if not relevant_ids:
        return 0.0

    top_k = recommended[:k]

    relevant_count = sum(
        1 for movie in top_k
        if str(movie["tmdb_id"]) in relevant_ids
    )

    return relevant_count / len(relevant_ids)


def hit_rate_at_k(recommended, relevant_ids, k=TOP_K):

    top_k = recommended[:k]

    return float(
        any(
            str(movie["tmdb_id"]) in relevant_ids
            for movie in top_k
        )
    )


def ndcg_at_k(recommended, relevance_by_id, k=TOP_K):

    top_k = recommended[:k]

    dcg = sum(
        (2 ** relevance_by_id.get(str(movie["tmdb_id"]), 0) - 1)
        / math.log2(position + 2)
        for position, movie in enumerate(top_k)
    )

    ideal_relevances = sorted(
        relevance_by_id.values(),
        reverse=True
    )[:k]

    idcg = sum(
        (2 ** relevance - 1) / math.log2(position + 2)
        for position, relevance in enumerate(ideal_relevances)
    )

    return dcg / idcg if idcg > 0 else 0.0

# ==========================================
# RUN OFFLINE EVALUATION
# ==========================================

def evaluate_taste_bridge():

    history_movies, original_candidates = load_evaluation_data()

    all_results = []

    for seed in RANDOM_SEEDS:

        print("\n" + "=" * 60)
        print(f"RUNNING EVALUATION - SEED {seed}")
        print("=" * 60)

        train_history, test_movies, evaluation_candidates = (
            create_holdout_split(
                history_movies,
                original_candidates,
                seed
            )
        )

        # Learn weights using training data only.
        bridge.KEYWORD_IDF_WEIGHTS = bridge.calculate_keyword_idf(
            train_history,
            original_candidates
        )

        bridge.KEYWORD_PREFERENCE_WEIGHTS = (
            bridge.calculate_keyword_preference(train_history)
        )

        # Generate full candidate ranking.
        recommendations = bridge.generate_taste_bridges(
            train_history,
            evaluation_candidates
        )

        # Build relevance labels.
        relevant_ids = set()
        relevance_by_id = {}

        for movie in test_movies:

            movie_id = str(movie["tmdb_id"])
            relevance = get_relevance(movie)

            relevance_by_id[movie_id] = relevance

            if float(movie["rating"]) >= MIN_RELEVANT_RATING:
                relevant_ids.add(movie_id)

        test_ids = {
            str(movie["tmdb_id"])
            for movie in test_movies
        }

        # Ranking restricted to held-out movies.
        labeled_recommendations = [
            movie for movie in recommendations
            if str(movie["tmdb_id"]) in test_ids
        ]

        # Full-pool metrics.
        full_precision = precision_at_k(
            recommendations, relevant_ids
        )

        full_recall = recall_at_k(
            recommendations, relevant_ids
        )

        full_hit_rate = hit_rate_at_k(
            recommendations, relevant_ids
        )

        # Conditional held-out metrics.
        conditional_precision = precision_at_k(
            labeled_recommendations, relevant_ids
        )

        conditional_ndcg = ndcg_at_k(
            labeled_recommendations, relevance_by_id
        )

        result = {
            "seed": seed,
            "training_movies": len(train_history),
            "held_out_movies": len(test_movies),
            "relevant_movies": len(relevant_ids),
            "recommendations_generated": len(recommendations),
            "full_pool_precision_at_10": full_precision,
            "full_pool_recall_at_10": full_recall,
            "conditional_precision_at_10": conditional_precision,
            "conditional_ndcg_at_10": conditional_ndcg,
            "hit_rate_at_10": full_hit_rate
        }

        all_results.append(result)

        print("\nMETRICS")
        print("-" * 45)
        print(f"Full-pool Precision@10:       {full_precision:.4f}")
        print(f"Full-pool Recall@10:          {full_recall:.4f}")
        print(f"Conditional Precision@10:     {conditional_precision:.4f}")
        print(f"Conditional NDCG@10:          {conditional_ndcg:.4f}")
        print(f"Full-pool Hit Rate@10:        {full_hit_rate:.4f}")

    # ==========================================
    # AGGREGATE RESULTS
    # ==========================================

    metric_names = [
        "full_pool_precision_at_10",
        "full_pool_recall_at_10",
        "conditional_precision_at_10",
        "conditional_ndcg_at_10",
        "hit_rate_at_10"
    ]

    aggregate_results = {}

    print("\n" + "=" * 65)
    print("CINEMIND AI - V2.5 MULTI-SEED EVALUATION")
    print("=" * 65)

    for metric in metric_names:

        values = [result[metric] for result in all_results]

        average = statistics.mean(values)
        std_dev = statistics.pstdev(values)

        aggregate_results[metric] = {
            "mean": round(average, 4),
            "std_dev": round(std_dev, 4)
        }

        print(
            f"{metric:<35} "
            f"Mean: {average:.4f} | "
            f"Std: {std_dev:.4f}"
        )

    # ==========================================
    # SAVE REPORT
    # ==========================================

    report = {
        "version": "V2.5",
        "evaluation_type": "multi_seed_holdout",
        "random_seeds": RANDOM_SEEDS,
        "test_size": TEST_SIZE,
        "top_k": TOP_K,
        "runs": all_results,
        "aggregate_results": aggregate_results,
        "metric_notes": {
            "full_pool_precision_at_10": (
                "Lower-bound proxy: unjudged candidates are not "
                "known to be irrelevant."
            ),
            "conditional_precision_at_10": (
                "Precision among held-out rated movies only."
            ),
            "conditional_ndcg_at_10": (
                "NDCG among held-out rated movies only."
            )
        }
    }

    output_file = DATA_DIR / (
        "taste_bridge_evaluation_v2_5_multiseed.json"
    )

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4, ensure_ascii=False)

    print("\nReport saved to:", output_file)

if __name__ == "__main__":
    evaluate_taste_bridge()