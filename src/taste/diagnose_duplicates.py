
import csv
from collections import defaultdict

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MOVIES_FILE = PROJECT_ROOT / "data" / "processed" / "movies.csv"

groups = defaultdict(list)

with open(MOVIES_FILE, "r", encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)

    for movie in reader:
        key = (
            movie["title"].strip().casefold(),
            movie["year"].strip()
        )
        groups[key].append(movie)

duplicates = {
    key: records
    for key, records in groups.items()
    if len(records) > 1
}

conflicts = []

for key, records in duplicates.items():

    fields = ["rating", "watched", "liked", "has_review"]

    for field in fields:
        values = {
            record.get(field, "").strip().lower()
            for record in records
        }

        if len(values) > 1:
            conflicts.append((key, records))
            break

print("=" * 55)
print("DUPLICATE RECORD DIAGNOSTIC")
print("=" * 55)

print("Total CSV records:", sum(len(v) for v in groups.values()))
print("Unique title/year groups:", len(groups))
print("Duplicate groups:", len(duplicates))
print("Groups with conflicting feedback:", len(conflicts))

print("\nFIRST 20 CONFLICTING GROUPS")

for key, records in conflicts[:20]:

    print("\nMovie:", key)

    for record in records:
        print({
            "rating": record.get("rating"),
            "watched": record.get("watched"),
            "liked": record.get("liked"),
            "has_review": record.get("has_review")
        })
