import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT / "src" / "metadata"))

from tmdb_client import TMDBClient

client = TMDBClient()

details = client.get_movie_details(781732)

print("Movie:", details.get("title"))
print("Collection:", details.get("belongs_to_collection"))
print("Field exists:", "belongs_to_collection" in details)