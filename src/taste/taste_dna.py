
import json
import math
from pathlib import Path
from collections import defaultdict


PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = PROJECT_ROOT / "data" / "processed" / "movie_features.json"
OUTPUT_FILE = PROJECT_ROOT / "data" / "processed" / "taste_dna.json"


# Evidence strength for each movie
def calculate_movie_weight(movie):
    if movie["rating"] is not None:
        return 1.0

    if movie["liked"]:
        return 0.75

    return 0.0


# Confidence depends on the amount of evidence
def calculate_confidence(count):
    return round(1 - math.exp(-count / 5), 3)


# Aggregate preference signals for a feature
def aggregate_preferences(features):

    categories = ["genres", "directors", "cast", "keywords"]

    stats = {
        category: defaultdict(lambda: {
            "weighted_score": 0.0,
            "total_weight": 0.0,
            "positive_count": 0,
            "negative_count": 0,
            "movie_titles": []
        })
        for category in categories
    }
    for movie in features:

        weight = calculate_movie_weight(movie)
        signal = movie["preference_signal"]

        if weight == 0:
            continue

        for category in ["genres", "directors", "cast", "keywords"]:

            for feature in set(movie.get(category, [])):

                item = stats[category][feature]

                item["weighted_score"] += signal * weight
                item["total_weight"] += weight

                if signal > 0:
                    item["positive_count"] += 1
                elif signal < 0:
                    item["negative_count"] += 1

                item["movie_titles"].append(movie["title"])

    results = {}

    for category, values in stats.items():

        results[category] = {}

        for feature, item in values.items():

            count = item["positive_count"] + item["negative_count"]

            average_score = (
                item["weighted_score"] / item["total_weight"]
                if item["total_weight"] > 0
                else 0
            )

            confidence = calculate_confidence(count)

            results[category][feature] = {
                "score": round(average_score, 3),
                "confidence": confidence,
                "evidence_count": count,
                "positive_count": item["positive_count"],
                "negative_count": item["negative_count"],
                "supporting_movies": sorted(set(item["movie_titles"]))
            }

    return results


def main():

    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        features = json.load(f)

    taste_profile = aggregate_preferences(features)

    
    # Generate reliable ranked summaries
    summary = {}

    MIN_EVIDENCE = {
        "genres": 3,
        "directors": 3,
        "cast": 3,
        "keywords": 4
    }

    for category, items in taste_profile.items():

        minimum = MIN_EVIDENCE[category]

        ranked = []

        for name, data in items.items():

            # Ignore features with insufficient evidence
            if data["evidence_count"] < minimum:
                continue

            # Confidence-adjusted score
            adjusted_score = (
                data["score"] * data["confidence"]
            )

            ranked.append({
                "name": name,
                **data,
                "adjusted_score": round(adjusted_score, 3)
            })

        ranked.sort(
            key=lambda x: x["adjusted_score"],
            reverse=True
        )

        summary[category] = {
            "strong_preferences": [
                item for item in ranked
                if item["adjusted_score"] >= 0.20
            ][:10],

            "emerging_preferences": [
                item for item in ranked
                if 0 < item["adjusted_score"] < 0.20
            ][:10],

            "negative_preferences": [
                item for item in ranked
                if item["adjusted_score"] <= -0.10
            ][:10]
        }


    output = {
        "profile_version": "1.0",
        "movies_analyzed": len(features),
        "taste_profile": taste_profile,
        "summary": summary
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=4, ensure_ascii=False)

    print("\nCINEMIND AI - TASTE DNA GENERATED")
    print("=" * 45)
    print("Movies analyzed:", len(features))

    
    for category, data in summary.items():

        print(f"\n{category.upper()}")

        print("\nStrong preferences:")

        for item in data["strong_preferences"][:5]:
            print(
                f"  {item['name']}: "
                f"score={item['adjusted_score']}, "
                f"evidence={item['evidence_count']}"
            )

        print("\nEmerging preferences:")

        for item in data["emerging_preferences"][:5]:
            print(
                f"  {item['name']}: "
                f"score={item['adjusted_score']}, "
                f"evidence={item['evidence_count']}"
            )

        print("\nNegative preferences:")

        for item in data["negative_preferences"][:5]:
            print(
                f"  {item['name']}: "
                f"score={item['adjusted_score']}, "
                f"evidence={item['evidence_count']}"
            )


    print("\nTaste DNA saved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
