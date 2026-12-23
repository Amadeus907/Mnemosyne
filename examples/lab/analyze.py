import csv
from pathlib import Path

with Path(__file__).with_name("run1.csv").open() as stream:
    outcomes = [int(row["success"]) for row in csv.DictReader(stream)]
print(f"Success rate: {sum(outcomes)/len(outcomes):.1%}")
