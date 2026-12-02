
import json
from pathlib import Path

DATA = Path("data/processed")

with open(DATA / "taste_dna_v2_baseline.json", encoding="utf-8") as f:
    v2 = json.load(f)["taste_profile"]

with open(DATA / "taste_dna_v3.json", encoding="utf-8") as f:
    v3 = json.load(f)["taste_profile"]

for category in ["genres", "directors", "cast", "keywords"]:

    print("\n==========", category.upper(), "==========")

    # Only compare features with meaningful evidence
    features = [
        (name, data)
        for name, data in v2[category].items()
        if data["evidence_count"] >= 3
    ]

    features.sort(
        key=lambda item: item[1]["score"],
        reverse=True
    )

    for name, old in features[:10]:

        new = v3[category].get(name.lower())

        print(f"\n{name}")

        print(
            f"  V2: score={old['score']}, "
            f"evidence={old['evidence_count']}, "
            f"confidence={old['confidence']}"
        )

        if new:
            print(
                f"  V3: score={new['score']}, "
                f"evidence={new['evidence_count']}, "
                f"confidence={new['confidence']}, "
                f"franchises={new['franchise_evidence_count']}, "
                f"standalone={new['standalone_evidence_count']}"
            )
        else:
            print("  V3: NOT FOUND / FILTERED")
