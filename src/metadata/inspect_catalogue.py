
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "processed"

files = [
    "movie_features.json",
    "tmdb_metadata.json",
    "taste_dna.json"
]

for filename in files:
    path = DATA / filename

    print("\n" + "=" * 60)
    print(filename)
    print("=" * 60)

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    print("Top-level type:", type(data).__name__)

    if isinstance(data, dict):
        print("Top-level keys:", list(data.keys())[:15])

        for key, value in data.items():
            if isinstance(value, (dict, list)):
                print(f"\nSection: {key}")
                print("Type:", type(value).__name__)
                print("Count:", len(value))

                if value:
                    sample = (
                        value[0] if isinstance(value, list)
                        else next(iter(value.values()))
                    )
                    print("Sample:", str(sample)[:500])
                    break

    elif isinstance(data, list):
        print("Record count:", len(data))
        if data:
            print("Sample:", str(data[0])[:500])
