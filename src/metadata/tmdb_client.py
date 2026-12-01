
import os
import json
import time
import hashlib
import requests

from pathlib import Path
from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")

TOKEN = os.getenv("TMDB_READ_ACCESS_TOKEN")

BASE_URL = "https://api.themoviedb.org/3"

CACHE_DIR = PROJECT_ROOT / "data" / "cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)


class TMDBClient:

    def __init__(self):
        if not TOKEN:
            raise ValueError(
                "TMDB_READ_ACCESS_TOKEN missing from .env"
            )

        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {TOKEN}",
            "accept": "application/json"
        })


    def discover_movies(
        self,
        genre_ids=None,
        page=1,
        min_vote_count=50,
        min_year=2000,
        sort_by="popularity.desc"
    ):
        """
        Discover movie candidates from TMDB.
        Returns movies matching the requested genre IDs.
        """

        url = f"{BASE_URL}/discover/movie"

        params = {
            "include_adult": False,
            "include_video": False,
            "sort_by": sort_by,
            "vote_count.gte": min_vote_count,
            "primary_release_date.gte": f"{min_year}-01-01",
            "page": page
        }

        if genre_ids:
            params["with_genres"] = ",".join(
                str(genre_id) for genre_id in genre_ids
            )

        response = self.session.get(
            url,
            params=params,
            timeout=30
        )

        response.raise_for_status()

        data = response.json()

        return {
            "page": data.get("page", page),
            "total_pages": data.get("total_pages", 0),
            "total_results": data.get("total_results", 0),
            "results": data.get("results", [])
        }


    def request(self, endpoint, params=None):
        url = f"{BASE_URL}/{endpoint}"

        response = self.session.get(
            url,
            params=params,
            timeout=(15, 45)
        )

        response.raise_for_status()
        return response.json()

    def search_movie(self, title, year=None):

        params = {
            "query": title,
            "include_adult": False
        }

        if year:
            params["year"] = year

        data = self.request("search/movie", params)

        results = data.get("results", [])

        if not results:
            return None

        # Prefer exact title matches
        normalized_title = title.lower().strip()

        exact_matches = [
            movie for movie in results
            if movie.get("title", "").lower().strip()
            == normalized_title
        ]

        candidates = exact_matches or results

        if year:
            year_matches = [
                movie for movie in candidates
                if movie.get("release_date", "").startswith(str(year))
            ]

            if year_matches:
                candidates = year_matches

        return candidates[0]

    def get_movie_details(self, tmdb_id):

        return self.request(
            f"movie/{tmdb_id}",
            params={"append_to_response": "credits,keywords"}
        )

    def enrich_movie(self, title, year=None):

        cache_key = f"{title.strip().lower()}_{year}"

        cache_hash = hashlib.sha256(
            cache_key.encode("utf-8")
        ).hexdigest()[:16]

        cache_file = CACHE_DIR / f"movie_{cache_hash}.json"

        if cache_file.exists():
            with open(cache_file, "r", encoding="utf-8") as file:
                cached_data = json.load(file)

            if "belongs_to_collection" in cached_data:
                return cached_data

        result = self.search_movie(title, year)

        if not result:
            return None

        details = self.get_movie_details(result["id"])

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

        metadata = {
            "tmdb_id": details.get("id"),
            "title": details.get("title"),
            "release_date": details.get("release_date"),
            "genres": genres,
            "directors": directors,
            "cast": cast,
            "keywords": keywords,
            "overview": details.get("overview"),
            "original_language": details.get("original_language"),
            "belongs_to_collection": details.get("belongs_to_collection"),
            "production_countries": [
                country["name"]
                for country in details.get("production_countries", [])
            ]
        }

        with open(cache_file, "w", encoding="utf-8") as file:
            json.dump(metadata, file, indent=4, ensure_ascii=False)

        time.sleep(0.25)

        return metadata
