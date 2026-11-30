
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

FILE = PROJECT_ROOT / "data" / "processed" / "tmdb_metadata.json"

with open(FILE, "r", encoding="utf-8") as f:
    results = json.load(f)

for key, item in results.items():

    status = item.get("status")

    if status in {"needs_review", "not_found", "error"}:

        print("\n" + "=" * 55)
        print("Letterboxd title:", item.get("letterboxd_title"))
        print("Letterboxd year:", item.get("letterboxd_year"))
        print("Status:", status)

        metadata = item.get("metadata")

        if metadata:
            print("TMDB title:", metadata.get("title"))
            print("TMDB release date:", metadata.get("release_date"))
            print("TMDB ID:", metadata.get("tmdb_id"))

        if item.get("error"):
            print("Error:", item["error"])
