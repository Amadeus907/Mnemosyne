# Mnemosyne 1.0.0

First stable release for research project handoffs.

- Inventory a project locally and generate a standalone HTML report.
- Review matching content with SHA-256 and file identity counts.
- Create portable snapshots from selected files and verify restored copies.
- Use the included Codex skill to trace results and document recovery steps.

## Installation

Download the release ZIP and extract it. Copy the amadeus-project-archivist folder into your Codex skills directory or run the Python CLI directly. Try the synthetic experiment in README.md first.

## Scope

Use trusted, stable local folders. Reports can reveal private names. Native NTFS compression is an optional agent-guided workflow. The CLI never compresses source files in place or deletes them.

The preview CLI syntax has changed. Use scan, pack and verify as documented in README.md. Keep previous snapshots and their original verification tools until you confirm compatibility.
