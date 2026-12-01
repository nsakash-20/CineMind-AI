
import json
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[2]
FILE = ROOT / "data" / "processed" / "taste_dna.json"

with open(FILE, "r", encoding="utf-8") as f:
    data = json.load(f)

keywords = data["taste_profile"]["keywords"]

counts = Counter(
    details.get("evidence_count", 0)
    for details in keywords.values()
)

print("\nCINEMIND AI - KEYWORD EVIDENCE DIAGNOSTICS")
print("=" * 55)

print("Total keyword records:", len(keywords))
print("\nEvidence distribution:")

for evidence, count in sorted(counts.items()):
    print(f"{evidence} movie(s): {count} keywords")

print("\nKeywords with evidence >= 4:")

trusted = [
    (name, details)
    for name, details in keywords.items()
    if details.get("evidence_count", 0) >= 4
]

print("Count:", len(trusted))

for name, details in sorted(
    trusted,
    key=lambda item: item[1].get("score", 0),
    reverse=True
):
    print(
        f"{name}: "
        f"score={details['score']:.3f}, "
        f"evidence={details['evidence_count']}, "
        f"positive={details['positive_count']}, "
        f"negative={details['negative_count']}"
    )
