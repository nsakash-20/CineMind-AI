
from tmdb_client import TMDBClient

client = TMDBClient()

print("Discover method available:", hasattr(client, "discover_movies"))

result = client.discover_movies(
    genre_ids=[18, 53],
    page=1
)

print("\nTotal results:", result["total_results"])
print("Total pages:", result["total_pages"])

print("\nSample movies:")

for movie in result["results"][:5]:
    print(
        movie["title"],
        "|",
        movie.get("release_date"),
        "| Rating:",
        movie.get("vote_average")
    )
