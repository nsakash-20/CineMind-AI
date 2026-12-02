
import json
import math
from pathlib import Path
from collections import defaultdict
import re

PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = PROJECT_ROOT / "data" / "processed" / "movie_features_v3.json"
OUTPUT_FILE = PROJECT_ROOT / "data" / "processed" / "taste_dna_v3.json"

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
        feature = str(feature).strip().lower()

        if re.fullmatch(r"(18|19|20)\d{2}s", feature):
            return True

        if feature in {
            "los angeles",
            "los angeles, california",
            "san francisco, california",
            "new york city",
            "paris, france",
            "marvel cinematic universe (mcu)",
            "dc extended universe (dceu)",
        }:
            return True

        return False


def is_valid_feature(category, feature):
    feature = str(feature).strip().lower()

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


def calculate_movie_weight(movie):
    if movie["rating"] is not None:
        return 1.0

    if movie["liked"]:
        return 0.75

    return 0.0


def calculate_confidence(count):
    return round(1 - math.exp(-count / 5), 3)


def get_evidence_group(movie):
    collection_id = movie.get("collection_id")

    if collection_id is not None:
        return ("franchise", str(collection_id))

    return ("standalone", str(movie.get("tmdb_id", movie["title"])))


def aggregate_preferences(features):

    categories = ["genres", "directors", "cast", "keywords"]

    # Collect movie contributions by feature and evidence group
    grouped_stats = {
        category: defaultdict(lambda: defaultdict(list))
        for category in categories
    }

    for category in categories:

        for movie in features:

            weight = calculate_movie_weight(movie)

            if weight == 0:
                continue

            signal = movie["preference_signal"]
            group_type, group_id = get_evidence_group(movie)

            for raw_feature in set(movie.get(category, [])):

                feature = str(raw_feature).strip().lower()

                if not is_valid_feature(category, feature):
                    continue

                grouped_stats[category][feature][
                    (group_type, group_id)
                ].append({
                    "signal": signal,
                    "weight": weight,
                    "title": movie["title"],
                    "collection_name": movie.get("collection_name")
                })

    results = {}

    for category in categories:

        results[category] = {}

        for feature, groups in grouped_stats[category].items():

            weighted_score = 0.0
            total_weight = 0.0

            positive_count = 0
            negative_count = 0

            franchise_count = 0
            standalone_count = 0
            movie_evidence_count = 0

            supporting_movies = set()
            supporting_collections = {}

            for (group_type, group_id), contributions in groups.items():

                # One aggregated observation per franchise or standalone movie
                group_total_weight = sum(
                    item["weight"] for item in contributions
                )

                group_score = (
                    sum(
                        item["signal"] * item["weight"]
                        for item in contributions
                    ) / group_total_weight
                )

                # Average weight prevents larger franchises gaining extra influence
                group_weight = (
                    group_total_weight / len(contributions)
                )

                weighted_score += group_score * group_weight
                total_weight += group_weight

                movie_evidence_count += len(contributions)

                for item in contributions:
                    supporting_movies.add(item["title"])

                if group_type == "franchise":

                    franchise_count += 1

                    collection_name = next(
                        (
                            item["collection_name"]
                            for item in contributions
                            if item["collection_name"]
                        ),
                        "Unknown collection"
                    )

                    supporting_collections[group_id] = collection_name

                else:
                    standalone_count += 1

                if group_score > 0:
                    positive_count += 1
                elif group_score < 0:
                    negative_count += 1

            evidence_count = franchise_count + standalone_count

            average_score = (
                weighted_score / total_weight
                if total_weight > 0
                else 0
            )

            results[category][feature] = {
                "score": round(average_score, 3),
                "confidence": calculate_confidence(evidence_count),
                "evidence_count": evidence_count,
                "positive_count": positive_count,
                "negative_count": negative_count,
                "franchise_evidence_count": franchise_count,
                "standalone_evidence_count": standalone_count,
                "original_movie_evidence_count": movie_evidence_count,
                "supporting_movies": sorted(supporting_movies),
                "supporting_collections": [
                    {
                        "id": collection_id,
                        "name": name
                    }
                    for collection_id, name in sorted(
                        supporting_collections.items()
                    )
                ]
            }

    return results


def generate_summary(taste_profile):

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

            if data["evidence_count"] < minimum:
                continue

            adjusted_score = data["score"] * data["confidence"]

            ranked.append({
                "name": name,
                **data,
                "adjusted_score": round(adjusted_score, 3)
            })

        ranked.sort(
            key=lambda item: item["adjusted_score"],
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

    return summary


def main():

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        features = json.load(file)

    taste_profile = aggregate_preferences(features)
    summary = generate_summary(taste_profile)

    franchise_movies = sum(
        movie.get("collection_id") is not None
        for movie in features
    )

    standalone_movies = len(features) - franchise_movies

    output = {
        "profile_version": "3.0",
        "aggregation_method": "franchise_aware_evidence_grouping",
        "movies_analyzed": len(features),

        "evidence_overview": {
            "franchise_movies": franchise_movies,
            "standalone_movies": standalone_movies,
            "unique_collections": len({
                movie["collection_id"]
                for movie in features
                if movie.get("collection_id") is not None
            })
        },
                
        "taste_profile": taste_profile,
        "summary": summary
        }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(output, file, indent=4, ensure_ascii=False)

    print("\nCINEMIND AI - TASTE DNA V3")
    print("=" * 45)

    print("Movies analyzed:", len(features))
    print("Franchise movies:", franchise_movies)
    print("Standalone movies:", standalone_movies)
    print("Unique collections:", output["evidence_overview"]["unique_collections"])

    for category, data in summary.items():

        print(f"\n{category.upper()}")
        print("\nStrong preferences:")

        for item in data["strong_preferences"][:5]:
            print(
                f"  {item['name']}: "
                f"score={item['adjusted_score']}, "
                f"evidence={item['evidence_count']} "
                f"(franchises={item['franchise_evidence_count']}, "
                f"standalone={item['standalone_evidence_count']})"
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

    print("\nTaste DNA V3 saved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
