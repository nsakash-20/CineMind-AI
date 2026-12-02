
import csv
import json
from pathlib import Path
from collections import Counter


PROJECT_ROOT = Path(__file__).resolve().parents[2]

MOVIES_FILE = PROJECT_ROOT / "data" / "processed" / "movies.csv"
METADATA_FILE = PROJECT_ROOT / "data" / "processed" / "tmdb_metadata.json"

OUTPUT_DIR = PROJECT_ROOT / "data" / "processed"
OUTPUT_FILE = OUTPUT_DIR / "movie_features_v3.json"
REPORT_FILE = OUTPUT_DIR / "feature_extraction_report_v3.json"

def normalize_title(title):
    return str(title).strip().casefold()


def parse_bool(value):
    return str(value).strip().lower() in {"true", "1", "yes"}


def calculate_preference(rating, liked):

    if rating is not None:
        return max(-1.0, min(1.0, (rating - 2.75) / 2.25))

    if liked:
        return 0.65

    return 0.0


def merge_letterboxd_records(rows):

    merged = {}

    for movie in rows:

        key = (
            normalize_title(movie["title"]),
            str(movie["year"]).strip()
        )

        if key not in merged:
            merged[key] = {
                "title": movie["title"],
                "year": movie["year"],
                "rating": None,
                "watched": False,
                "liked": False,
                "has_review": False,
                "rating_conflict": False
            }

        record = merged[key]

        # Preserve any watched record
        record["watched"] = (
            record["watched"] or parse_bool(movie.get("watched"))
        )

        # Preserve any like record
        record["liked"] = (
            record["liked"] or parse_bool(movie.get("liked"))
        )

        # Preserve any review record
        record["has_review"] = (
            record["has_review"] or parse_bool(movie.get("has_review"))
        )

        # Preserve non-empty ratings
        rating_value = movie.get("rating", "").strip()

        if rating_value:

            rating = float(rating_value)

            if record["rating"] is None:
                record["rating"] = rating

            elif record["rating"] != rating:
                record["rating_conflict"] = True

    return merged


def main():

    # Load original Letterboxd records
    with open(MOVIES_FILE, "r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    # Merge duplicate records instead of overwriting them
    movie_lookup = merge_letterboxd_records(rows)

    # Load TMDB metadata
    with open(METADATA_FILE, "r", encoding="utf-8") as f:
        metadata_records = json.load(f)

    features = []

    unmatched_feedback = 0
    rating_conflicts = 0

    for record in metadata_records.values():

        if record.get("status") != "matched":
            continue

        metadata = record.get("metadata")

        if not metadata:
            continue

        title = record.get("letterboxd_title")
        year = record.get("letterboxd_year")

        key = (
            normalize_title(title),
            str(year).strip()
        )

        movie = movie_lookup.get(key)

        if movie is None:
            unmatched_feedback += 1
            continue

        rating = movie["rating"]
        liked = movie["liked"]

        if movie["rating_conflict"]:
            rating_conflicts += 1

        preference_signal = calculate_preference(rating, liked)

        if rating is not None and liked:
            feedback_type = "rating_and_like"
        elif rating is not None:
            feedback_type = "rating"
        elif liked:
            feedback_type = "like_only"
        else:
            feedback_type = "watched_unrated"

        feature_record = {
            "title": title,
            "year": year,
            "tmdb_id": metadata.get("tmdb_id"),
	    "belongs_to_collection": metadata.get("belongs_to_collection"),

	    "collection_id": (
    		metadata.get("belongs_to_collection", {}).get("id")
    		if metadata.get("belongs_to_collection")
    		else None
	    ),

  	    "collection_name": (
    		metadata.get("belongs_to_collection", {}).get("name")
    		if metadata.get("belongs_to_collection")
    		else None
	    ),

            "rating": rating,
            "liked": liked,
            "has_review": movie["has_review"],
            "watched": movie["watched"],

            "feedback_type": feedback_type,
            "preference_signal": round(preference_signal, 4),

            "genres": metadata.get("genres", []),
            "directors": metadata.get("directors", []),
            "cast": metadata.get("cast", []),
            "keywords": metadata.get("keywords", []),

            "overview": metadata.get("overview", ""),
            "original_language": metadata.get("original_language", ""),
            "production_countries": metadata.get(
                "production_countries", []
            )
        }

        features.append(feature_record)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Save extracted features
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(features, f, indent=4, ensure_ascii=False)

    # Generate report
    feedback_counts = Counter(
        movie["feedback_type"] for movie in features
    )

    report = {
        "original_csv_records": len(rows),
        "unique_title_year_records": len(movie_lookup),
        "verified_tmdb_matches": sum(
            item.get("status") == "matched"
            for item in metadata_records.values()
        ),
        "features_extracted": len(features),
	"franchise_movies": sum(
    		movie["collection_id"] is not None for movie in features
	),
	"standalone_movies": sum(
    		movie["collection_id"] is None for movie in features
	),
	"unique_collections": len({
    		movie["collection_id"]
    		for movie in features
    		if movie["collection_id"] is not None
	}),
        "unmatched_feedback": unmatched_feedback,
        "rating_conflicts": rating_conflicts,
        "rating_and_like": feedback_counts["rating_and_like"],
        "rating_only": feedback_counts["rating"],
        "like_only": feedback_counts["like_only"],
        "watched_unrated": feedback_counts["watched_unrated"]
    }

    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=4)

    print("\nFEATURE EXTRACTION COMPLETED!")
    print("=" * 45)
    print(json.dumps(report, indent=4))
    print("\nOutput:", OUTPUT_FILE)


if __name__ == "__main__":
    main()


