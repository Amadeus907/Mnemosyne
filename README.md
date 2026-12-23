# Mnemosyne

**v1.0.0** · Python 3.10+ · MIT · [Release notes](CHANGELOG.md)

**Return to a research project months later and reproduce the result.**

Mnemosyne combines a Codex skill for documenting research decisions with a small Python tool for inspecting files and checking snapshots. The tool runs locally with the Python standard library. You can try it without an AI account.

## A three-file experiment

Two CSVs have the same SHA-256 digest. One is the input to a paper figure. The other might be the only backup. Which can you remove?

Run this from the repository root with Python 3.10+.

```sh
python examples/lab/analyze.py
python amadeus-project-archivist/scripts/archive.py scan examples/lab --duplicates
```

The synthetic experiment prints `Success rate: 66.7%`. The scan reports three files and one matching pair.

| File | Evidence | Recommendation |
| --- | --- | --- |
| run1.csv | Read by analyze.py | Preserve at its original path |
| backup/run1.csv | Same bytes, separate file identity | Check backup history before deciding |
| analyze.py | Computes the reported value | Keep alongside the data |

The scanner establishes byte equality. Reading the analysis code explains why the path matters. See the [example handoff](examples/HANDOFF.md).

## Explore the offline report

```sh
python amadeus-project-archivist/scripts/archive.py scan examples/lab --duplicates --html inventory.html
```

Open the new HTML file locally. Expand the matching pair to see both paths. The report groups logical sizes by extension and lists up to 50 large files. It loads no external resources. Choose a fresh output path outside the scanned folder and keep reports private.

## Make a verified snapshot

Choose a new archive path outside the source tree. These commands write one ZIP in the repository root. Running the pack command again with the same name will fail by design.

```sh
python amadeus-project-archivist/scripts/archive.py pack examples/lab demo.zip run1.csv analyze.py
python amadeus-project-archivist/scripts/archive.py verify demo.zip
python amadeus-project-archivist/scripts/archive.py verify demo.zip --against examples/lab
```

To rehearse recovery, unpack your own trusted ZIP into a fresh, empty folder. Replace `examples/lab` in the final command with that folder. Run the restored analysis and compare its output. Verification checks listed files only and ignores unrelated local files.

## Use with Codex

Copy the entire [amadeus-project-archivist](amadeus-project-archivist) directory into your personal Codex skills directory, typically `~/.codex/skills/`. Keep any existing installation separate. Restart Codex and try this in a sample project.

> $amadeus-project-archivist Inventory this project without writing files. Trace the reported result to its inputs. Explain any repeated files and list what you could not verify.

For an authorized handoff, ask Codex to write a project memory and file index in a new external directory. The [skill instructions](amadeus-project-archivist/SKILL.md) cover classification, review and optional Windows NTFS compression. These steps require agent judgment and appropriate local tools. The CLI has no delete, move or in-place compression command.

## Operating limits

- Scan lists logical sizes, including every hard-link path. Use `--duplicates` to hash same-size, nonempty files. The number of distinct file IDs is a clue about hard links. No estimate of reclaimable disk space is implied.
- Repeat `--exclude private` for exact root-relative paths with forward slashes. Exclusions apply to scan only. Check skipped entries before interpreting results. Scan output may include private names.
- Work on stable, trusted local directories. Some credential names, links and offline files are skipped. Review every selected file for secrets. No content redaction or protection against concurrent malicious changes is provided.
- ZIP snapshots preserve selected file contents and relative names. They omit empty folders, permissions, alternate streams and hard-link relationships. Failed writes can leave partial archives. Keep independent backups.
- The manifest records relative names, sizes and SHA-256 hashes. Anyone able to replace the ZIP can also replace its manifest. Verify provenance separately. Only inspect trusted archives with adequate disk and memory limits.
- The CLI makes no network requests. Review your AI service's data policy before using Codex on sensitive projects.

## Contributors

- [Amadeus907](https://github.com/Amadeus907) created the project, defined the research workflow and maintains Mnemosyne.
- [OpenAI Codex](https://openai.com/codex/) assisted with implementation, testing, documentation and release preparation.

## Development

Run `python -B -m unittest discover -s tests -v`. The workflow targets Windows and Linux. Contributions should include a synthetic regression case and preserve the read-only default.

[MIT License](LICENSE) · Named after Mnemosyne, the Greek goddess of memory.
