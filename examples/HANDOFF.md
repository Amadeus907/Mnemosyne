# Experiment handoff

**Question** How many of three synthetic trials succeeded?

**Result** Two trials succeeded. The script displays 66.7% after rounding. This tiny fixture demonstrates recovery only.

**Reproduce** Run `python analyze.py` from the lab directory with Python 3.10+ and no third-party packages. The script reads the success column of run1.csv relative to its own location.

**Evidence** The two CSV paths have identical bytes. The analysis names only the root copy. The purpose and independence of the backup remain unverified.

**Recovery** Restore analyze.py and run1.csv side by side in a new directory, verify both against the snapshot and rerun the command. Keep the backup pending review.
