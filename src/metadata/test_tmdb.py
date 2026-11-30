from tmdb_client import TMDBClient

client = TMDBClient()

movie = client.enrich_movie("Inception", 2010)

if movie:
    print("TMDB connection successful!")
    print("Title:", movie["title"])
    print("Genres:", movie["genres"])
    print("Directors:", movie["directors"])
    print("Keywords:", movie["keywords"][:10])
else:
    print("Movie not found.")
