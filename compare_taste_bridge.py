
import json
from pathlib import Path

DATA_DIR = Path("data/processed")

BASELINE_FILE = DATA_DIR / "taste_bridge_recommendations.json"
V2_FILE = DATA_DIR / "taste_bridge_recommendations_v2.json"
V2_1_FILE = DATA_DIR / "taste_bridge_recommendations_v2_1.json"
V2_2_FILE = DATA_DIR / "taste_bridge_recommendations_v2_2.json"

def load_results(path):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


baseline = load_results(BASELINE_FILE)
v2 = load_results(V2_FILE)
v2_1 = load_results(V2_1_FILE)
v2_2 = load_results(V2_2_FILE)

baseline_rank = {
    str(movie["tmdb_id"]): i + 1
    for i, movie in enumerate(baseline)
}

v2_rank = {
    str(movie["tmdb_id"]): i + 1
    for i, movie in enumerate(v2)
}

baseline_map = {
    str(movie["tmdb_id"]): movie
    for movie in baseline
}

v2_map = {
    str(movie["tmdb_id"]): movie
    for movie in v2
}

v2_1_rank = {
    str(movie["tmdb_id"]): i + 1
    for i, movie in enumerate(v2_1)
}

v2_1_map = {
    str(movie["tmdb_id"]): movie
    for movie in v2_1
}

v2_2_map = {
    str(movie["tmdb_id"]): movie
    for movie in v2_2
}

v2_2_rank = {
    movie_id: rank
    for rank, movie_id in enumerate(v2_2_map, start=1)
}

common_ids = set(baseline_map) & set(v2_map)

print("\nCINEMIND AI - TASTE BRIDGE COMPARISON")
print("=" * 55)

print("Baseline candidates:", len(baseline))
print("V2 candidates:", len(v2))
print("Common candidates:", len(v2_1))
common_all=(
    set(baseline_map)
    &set(v2_map)
    &set(v2_1_map)
)
print("Common candidates across all versions:",len(common_all))

print("\nTOP 10 BASELINE COMPARISON")
print("=" * 55)

for movie in baseline[:10]:

    movie_id = str(movie["tmdb_id"])

    if movie_id not in v2_map:
        continue

    updated = v2_map[movie_id]
    updated_v2_1 = v2_1_map[movie_id]

    old_rank = baseline_rank[movie_id]
    new_rank = v2_rank[movie_id]

    old_score = movie["bridge_score"]
    new_score = updated["bridge_score"]

    print(f"\n{movie['title']}")
    print(f"  Baseline rank: {old_rank}")
    print(f"  V2 rank: {new_rank}")
    print(f"  Rank change: {new_rank - old_rank:+}")
    print(f"  Baseline score: {old_score:.4f}")
    print(f"  V2 score: {new_score:.4f}")
    print(f"  Score change: {new_score - old_score:+.4f}")

    print(
        f"  Supporting: "
        f"{movie['supporting_count']} -> "
        f"{updated['supporting_count']}"
    )

    print(
        f"  Opposing: "
        f"{movie['opposing_count']} -> "
        f"{updated['opposing_count']}"
    )

print("\nTOP 10 V2 RECOMMENDATIONS")
print("=" * 55)

for i, movie in enumerate(v2[:10], start=1):
    print(
        f"{i:2}. {movie['title']} "
        f"| Score: {movie['bridge_score']:.4f}"
    )

print("\nTOP 10 V2.1 RECOMMENDATIONS")
print("=" * 55)

for i, movie in enumerate(v2_1[:10], start=1):
    print(
        f"{i:2}. {movie['title']} "
        f"| Score: {movie['bridge_score']:.4f}"
    )

print("\nOVERALL RANKING STABILITY")
print("=" * 55)

rank_changes = [
    abs(baseline_rank[movie_id] - v2_rank[movie_id])
    for movie_id in common_ids
]

if rank_changes:
    average_change = sum(rank_changes) / len(rank_changes)
    unchanged = sum(change == 0 for change in rank_changes)

    print("Shared candidates:", len(common_ids))
    print(f"Average absolute rank change: {average_change:.2f}")
    print(f"Unchanged ranks: {unchanged}/{len(common_ids)}")


print("\nV2 vs V2.1 RANKING STABILITY")
print("=" * 55)

rank_changes_v2_1 = [
    abs(v2_rank[movie_id] - v2_1_rank[movie_id])
    for movie_id in set(v2_map) & set(v2_1_map)
]

if rank_changes_v2_1:
    average_change = sum(rank_changes_v2_1) / len(rank_changes_v2_1)
    unchanged = sum(change == 0 for change in rank_changes_v2_1)

    print("Shared candidates:", len(rank_changes_v2_1))
    print(f"Average absolute rank change: {average_change:.2f}")
    print(f"Unchanged ranks: {unchanged}/{len(rank_changes_v2_1)}")


print("\nV2.1 vs V2.2 RANKING STABILITY")
print("=" * 55)

rank_changes_v2_2 = [
    abs(v2_1_rank[movie_id] - v2_2_rank[movie_id])
    for movie_id in set(v2_1_map) & set(v2_2_map)
]

if rank_changes_v2_2:
    average_change = sum(rank_changes_v2_2) / len(rank_changes_v2_2)
    unchanged = sum(change == 0 for change in rank_changes_v2_2)

    print("Shared candidates:", len(rank_changes_v2_2))
    print(f"Average absolute rank change: {average_change:.2f}")
    print(f"Unchanged ranks: {unchanged}/{len(rank_changes_v2_2)}")


print("\nTOP 10 V2.2 RECOMMENDATIONS")
print("=" * 55)

for rank, (movie_id, item) in enumerate(
    sorted(
        v2_2_map.items(),
        key=lambda pair: pair[1]["bridge_score"],
        reverse=True
    )[:10],
    start=1
):
    print(
        f"{rank:2}. {item['title']} | "
        f"Score: {item['bridge_score']:.4f}"
    )


print("\nV2.1 vs V2.2 TOP 10 SCORE COMPARISON")
print("=" * 55)

for movie_id, item in list(v2_1_map.items())[:10]:
    updated = v2_2_map.get(movie_id)

    if updated:
        print(f"\n{item['title']}")
        print(f"  V2.1 score: {item['bridge_score']:.4f}")
        print(f"  V2.2 score: {updated['bridge_score']:.4f}")
        print(
            f"  Score change: "
            f"{updated['bridge_score'] - item['bridge_score']:+.4f}"
        )
print("\nCOMPARISON COMPLETE")

