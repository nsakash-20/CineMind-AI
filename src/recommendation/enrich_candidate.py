
import json
import time
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "src" / "metadata"))

from tmdb_client import TMDBClient

DATA_DIR = PROJECT_ROOT / "data" / "processed"

INPUT_FILE = DATA_DIR / "candidate_catalogue.json"
OUTPUT_FILE = DATA_DIR / "candidate_metadata.json"


def load_json(path):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def save_json(path, data):
    temp_path = path.with_suffix(".tmp")

    with open(temp_path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)

    temp_path.replace(path)


def main():

    candidates = load_json(INPUT_FILE)

    # Resume previously enriched candidates
    if OUTPUT_FILE.exists():
        enriched = load_json(OUTPUT_FILE)
    else:
        enriched = {}

    client = TMDBClient()

    print("Candidates:", len(candidates))
    print("Already enriched:", len(enriched))

    for index, movie in enumerate(candidates, start=1):

        tmdb_id = str(movie["tmdb_id"])

        if (
            tmdb_id in enriched
            and "belongs_to_collection" in enriched[tmdb_id]
        ):
            continue

        print(
            f"[{index}/{len(candidates)}] "
            f"Enriching: {movie['title']}"
        )

        try:
            details = client.get_movie_details(tmdb_id)

            credits = details.get("credits", {})
            keywords_data = details.get("keywords", {})

            directors = [
                person["name"]
                for person in credits.get("crew", [])
                if person.get("job") == "Director"
            ]

            cast = [
                person["name"]
                for person in credits.get("cast", [])[:10]
            ]

            genres = [
                genre["name"]
                for genre in details.get("genres", [])
            ]

            keywords = [
                keyword["name"]
                for keyword in keywords_data.get("keywords", [])
            ]

            enriched[tmdb_id] = {
                **movie,
                "genres": genres,
                "directors": directors,
                "cast": cast,
                "keywords": keywords,
                "overview": details.get("overview"),
                "original_language": details.get(
                    "original_language"
                ),
                "belongs_to_collection": details.get("belongs_to_collection"),
                "metadata_status": "enriched"
            }

            time.sleep(0.25)

        except Exception as error:
            print("  ERROR:", error)

            enriched[tmdb_id] = {
                **movie,
                "metadata_status": "error",
                "error": str(error)
            }

        # Save progress after every candidate
        save_json(OUTPUT_FILE, enriched)

    successful = sum(
        1 for movie in enriched.values()
        if movie.get("metadata_status") == "enriched"
    )

    failed = len(enriched) - successful

    print("\n" + "=" * 45)
    print("CANDIDATE ENRICHMENT COMPLETE")
    print("=" * 45)
    print("Total candidates:", len(candidates))
    print("Successfully enriched:", successful)
    print("Failed:", failed)
    print("Output:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
