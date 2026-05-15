# Memory Schema

Persistent memory is represented by `MemorySnapshot`.

- `characters`: recurring named entities or story characters.
- `concepts`: concept bible entries with definition, aliases, and first chapter.
- `callbacks`: setup/payoff continuity index.
- `facts`: grounded facts with citation IDs and chapter provenance.
- `tone_profile`: tonality fingerprint used by all prose surfaces.
- `decision_log`: timestamped decisions made by agents.

Memory is not context-window stuffing. Agents may read snapshots, but updates are written independently to `output/memory`.

