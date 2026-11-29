
import csv
import json
import re
import zipfile
from pathlib import Path
from collections import defaultdict


PROJECT_ROOT = Path(__file__).resolve().parents[2]
ZIP_PATH = PROJECT_ROOT / "data" / "raw" / "letterboxd-export.zip"
OUTPUT_DIR = PROJECT_ROOT / "data" / "processed"


def read_csv_from_zip(archive, filename):
    """Read a CSV file from the Letterboxd ZIP."""
    try:
        with archive.open(filename) as file:
            import io
            text = io.TextIOWrapper(file, encoding="utf-8-sig")
            return list(csv.DictReader(text))
    except KeyError:
        return []


def clean_text(value):
    return (value or "").strip()


def make_key(row):
    """Prefer Letterboxd URI; use title/year as fallback."""
    uri = clean_text(row.get("Letterboxd URI"))

    if uri:
        return uri.rstrip("/").lower()

    title = clean_text(row.get("Name")).lower()
    year = clean_text(row.get("Year"))

    return f"title:{title}|year:{year}"


def normalize_movie(row):
    return {
        "title": clean_text(row.get("Name")),
        "year": clean_text(row.get("Year")),
        "letterboxd_uri": clean_text(row.get("Letterboxd URI")),
    }


def load_letterboxd_data():
    if not ZIP_PATH.exists():
        raise FileNotFoundError(
            f"Letterboxd ZIP not found: {ZIP_PATH}"
        )

    movies = {}
    diary_events = []
    watchlist = []

    with zipfile.ZipFile(ZIP_PATH, "r") as archive:

        watched_rows = read_csv_from_zip(archive, "watched.csv")
        rating_rows = read_csv_from_zip(archive, "ratings.csv")
        diary_rows = read_csv_from_zip(archive, "diary.csv")
        review_rows = read_csv_from_zip(archive, "reviews.csv")
        like_rows = read_csv_from_zip(archive, "likes/films.csv")
        watchlist_rows = read_csv_from_zip(archive, "watchlist.csv")

        # Watched films
        for row in watched_rows:
            key = make_key(row)
            movies.setdefault(key, normalize_movie(row))
            movies[key]["watched"] = True

        # Ratings
        for row in rating_rows:
            key = make_key(row)
            movies.setdefault(key, normalize_movie(row))

            rating = clean_text(row.get("Rating"))
            movies[key]["rating"] = float(rating) if rating else None

        # Explicit likes
        for row in like_rows:
            key = make_key(row)
            movies.setdefault(key, normalize_movie(row))
            movies[key]["liked"] = True

        # Diary: preserve every viewing event, including rewatches
        for row in diary_rows:
            key = make_key(row)
            movies.setdefault(key, normalize_movie(row))

            diary_events.append({
                "movie_key": key,
                "title": clean_text(row.get("Name")),
                "year": clean_text(row.get("Year")),
                "watched_date": clean_text(row.get("Watched Date")),
                "diary_date": clean_text(row.get("Date")),
                "rating": clean_text(row.get("Rating")),
                "rewatch": clean_text(row.get("Rewatch")),
                "tags": clean_text(row.get("Tags")),
            })

        # Reviews are counted, but their text is not mixed into ratings
        review_keys = set()
        for row in review_rows:
            key = make_key(row)
            review_keys.add(key)
            movies.setdefault(key, normalize_movie(row))

        # Watchlist is kept separately: these films are not preference evidence
        for row in watchlist_rows:
            item = normalize_movie(row)
            watchlist.append(item)

    
    # Apply consistent defaults
    for key, movie in movies.items():
        movie.setdefault("watched", False)
        movie.setdefault("liked", False)
        movie.setdefault("rating", None)

        # Match reviews using the original movie key
        movie["has_review"] = key in review_keys

        # Calculate preference signal
        if movie["rating"] is not None:
            rating = float(movie["rating"])
            movie["preference_signal"] = max(
                -1.0,
                min(1.0, (rating - 2.75) / 2.25)
            )
        elif movie["liked"]:
            movie["preference_signal"] = 0.65
        else:
            movie["preference_signal"] = 0.0

    # Return all processed data OUTSIDE the loop
    return movies, diary_events, watchlist, {
        "watched_rows": len(watched_rows),
        "rating_rows": len(rating_rows),
        "like_rows": len(like_rows),
        "diary_rows": len(diary_rows),
        "review_rows": len(review_rows),
        "watchlist_rows": len(watchlist_rows),
    }




def save_results(movies, diary_events, watchlist, source_counts):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    movie_rows = list(movies.values())

    # Find repeated title/year pairs with different URIs
    title_year_groups = defaultdict(set)

    for movie in movie_rows:
        pair = (
            movie["title"].strip().lower(),
            movie["year"]
        )
        if movie["title"]:
            title_year_groups[pair].add(movie["letterboxd_uri"])

    ambiguous = [
        {"title": title, "year": year, "uri_count": len(uris)}
        for (title, year), uris in title_year_groups.items()
        if len(uris) > 1
    ]

    def write_csv(filename, rows):
        if not rows:
            return

        with open(
            OUTPUT_DIR / filename,
            "w",
            newline="",
            encoding="utf-8-sig"
        ) as file:
            writer = csv.DictWriter(
                file,
                fieldnames=list(rows[0].keys())
            )
            writer.writeheader()
            writer.writerows(rows)

    write_csv("movies.csv", movie_rows)
    write_csv("diary_events.csv", diary_events)
    write_csv("watchlist.csv", watchlist)

    audit = {
        "source_counts": source_counts,
        "unique_movie_records": len(movie_rows),
        "diary_events_preserved": len(diary_events),
        "watchlist_records": len(watchlist),
        "rated_movies": sum(
            m["rating"] is not None for m in movie_rows
        ),
        "liked_movies": sum(m["liked"] for m in movie_rows),
        "reviewed_movies": sum(m["has_review"] for m in movie_rows),
        "ambiguous_title_year_matches": ambiguous,
        "metadata_status": "Not enriched yet",
    }

    with open(
        OUTPUT_DIR / "audit_report.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(audit, file, indent=4, ensure_ascii=False)

    return audit


def main():
    print("CineMind AI - Letterboxd Importer")
    print("--------------------------------")

    movies, diary, watchlist, counts = load_letterboxd_data()
    report = save_results(movies, diary, watchlist, counts)

    print("\nImport completed!")
    print("Unique movie records:", report["unique_movie_records"])
    print("Diary events:", report["diary_events_preserved"])
    print("Rated movies:", report["rated_movies"])
    print("Liked movies:", report["liked_movies"])
    print("Watchlist records:", report["watchlist_records"])
    print("\nOutput folder:", OUTPUT_DIR)


if __name__ == "__main__":
    main()
