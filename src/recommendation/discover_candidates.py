
import json
import sys
from pathlib import Path
from datetime import date

# Allow imports from the metadata folder
PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "src" / "metadata"))

from tmdb_client import TMDBClient


DATA_DIR = PROJECT_ROOT / "data" / "processed"

TASTE_FILE = DATA_DIR / "taste_dna.json"
FEATURES_FILE = DATA_DIR / "movie_features.json"

OUTPUT_FILE = DATA_DIR / "candidate_catalogue.json"
REPORT_FILE = DATA_DIR / "candidate_discovery_report.json"


# TMDB genre names and IDs
GENRE_IDS = {
    "Action": 28,
    "Adventure": 12,
    "Animation": 16,
    "Comedy": 35,
    "Crime": 80,
    "Drama": 18,
    "Family": 10751,
    "Fantasy": 14,
    "History": 36,
    "Horror": 27,
    "Music": 10402,
    "Mystery": 9648,
    "Romance": 10749,
    "Science Fiction": 878,
    "Thriller": 53,
    "War": 10752,
    "Western": 37
}


def load_json(path):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def main():

    taste_data = load_json(TASTE_FILE)
    watched_movies = load_json(FEATURES_FILE)
    excluded_watched_ids=set()

    # Exclude all movies already watched
    watched_ids = {
        movie["tmdb_id"]
        for movie in watched_movies
        if movie.get("tmdb_id") is not None
    }

    # Select the strongest genres from Taste DNA
    strong_genres = taste_data["summary"]["genres"][
        "strong_preferences"
    ]

    selected_genres = [
        item["name"]
        for item in strong_genres[:5]
        if item["name"] in GENRE_IDS
    ]

    print("Selected taste genres:", selected_genres)
    print("Watched movies to exclude:", len(watched_ids))

    client = TMDBClient()

    candidates = {}

    pages_per_genre = 2

    for genre in selected_genres:

        genre_id = GENRE_IDS[genre]

        print(f"\nDiscovering {genre} movies...")

        for page in range(1, pages_per_genre + 1):

            result = client.discover_movies(
                genre_ids=[genre_id],
                page=page,
                min_vote_count=100,
                min_year=2000,
                sort_by="popularity.desc"
            )

            for movie in result["results"]:

                tmdb_id = movie.get("id")
                release_date=movie.get("release_date")

                if not tmdb_id:
                    continue

                # Exclude watched movies
                if tmdb_id in watched_ids:
                    excluded_watched_ids.add(tmdb_id)
                    continue

                # Exclude duplicate candidates
                if tmdb_id in candidates:
                    continue

                if not release_date or release_date>date.today().isoformat():
                    continue

                candidates[tmdb_id] = {
                    "tmdb_id": tmdb_id,
                    "title": movie.get("title"),
                    "release_date": movie.get("release_date"),
                    "overview": movie.get("overview"),
                    "genre_ids": movie.get("genre_ids", []),
                    "vote_average": movie.get("vote_average"),
                    "vote_count": movie.get("vote_count"),
                    "popularity": movie.get("popularity"),
                    "original_language": movie.get(
                        "original_language"
                    ),
                    "poster_path": movie.get("poster_path")
                }

            print(
                f"  Page {page}: "
                f"{len(result['results'])} movies retrieved"
            )

    candidate_list = list(candidates.values())

    candidate_list.sort(
        key=lambda movie: movie.get("popularity") or 0,
        reverse=True
    )

    # Save candidate catalogue
    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(
            candidate_list,
            file,
            indent=4,
            ensure_ascii=False
        )

    report = {
        "genres_used": selected_genres,
        "watched_movies_excluded": len(watched_ids),
        "pages_per_genre": pages_per_genre,
        "candidate_count": len(candidate_list),
        "excluded_watched_count": len(excluded_watched_ids),
    }

    with open(REPORT_FILE, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print("\n" + "=" * 45)
    print("CANDIDATE DISCOVERY COMPLETE")
    print("=" * 45)
    print("Candidates discovered:", len(candidate_list))
    print("Catalogue:", OUTPUT_FILE)
    print("Report:", REPORT_FILE)

    print("\nTop 10 candidates:")

    for movie in candidate_list[:10]:
        print(
            movie["title"],
            "|",
            movie.get("release_date"),
            "| Popularity:",
            movie.get("popularity")
        )


if __name__ == "__main__":
    main()
