import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT / "src" / "metadata"))

from tmdb_client import TMDBClient

client = TMDBClient()

movie = client.enrich_movie("Animal", 2023)

print("\nCOLLECTION REFRESH TEST")
print("=======================")
print("Movie:", movie.get("title"))
print("TMDB ID:", movie.get("tmdb_id"))
print("Collection field exists:", "belongs_to_collection" in movie)
print("Collection:", movie.get("belongs_to_collection"))