# Benchmark record

Local machine: Python 3.12.3, shared CPU (grader runs Python 3.13, 1 CPU,
1.92 s wall cap per file). Timings are whole-process wall time for
`python3 -P -s main.py` with the input/output directories handed over via
environment variables, two trials per public file, all answers exact.

| file | boards | wall (s) |
| --- | ---: | ---: |
| ex1-brief | 1 | 0.083–0.124 |
| ex2-near | 12 | 0.087–0.089 |
| p1-practice | 10 | 0.461–0.464 |
| p2-practice | 13 | 0.416–0.424 |
| p3-practice | 12 | 0.313–0.331 |
| p4-practice | 12 | 0.460–0.465 |
| p5-longest | 13 | 0.694–0.702 |

Search alone over the five practice files: 396,435 node expansions,
about 1.95 s total locally. Startup (interpreter + base64 decode + inflate
of the nine tables, 9 MiB unpacked) is about 0.08 s of each run above.

## Design choices measured

- Manhattan / linear-conflict / walking-distance IDA* cannot make the cap
  (per the kit rules); additive pattern databases are required.
- One 5-5-5 partition (corner blocks): 1,379,164 expansions on p1–p5.
  Rows partition: far worse. A 6-6-3 partition was also built and was not
  better (1.61M expansions, larger tables, worse cache behaviour).
- Max of three partitions: 396,435 expansions. A fourth/fifth partition
  cut expansions by only ~10% while raising per-node cost by more.
  Partitions were chosen from candidates scored by mean heuristic value on
  practice plus 300 random solvable boards, then confirmed by expansion
  count; the chosen triple was the best of the top candidates by both.
- Tables store value minus group Manhattan distance, indexed directly by
  the base-16 placement code, so a move updates exactly one group code per
  partition and the heuristic is maintained incrementally. Blank is
  minimised over in the table (mean loss vs blank-aware tables about 0.12
  per group), which keeps lookup to one byte read.
- Bucketed A* (f-buckets, largest g first) beat a heap (about 1.89 s vs
  2.24 s over p1–p5) and plain LIFO fringe order (726k expansions).
- Encoding: deflate + base64 (978 KB text). Base85 was smaller but its
  decode cost about 96 ms per run locally; base64 decodes in about 2 ms.
  LZMA compressed smaller but inflated about 20 ms slower per run.

## Verification

- All seven public files reproduce the reference answers exactly, twice
  (deterministic output).
- 300 boards sampled from a breadth-first search to depth 13 from the
  solved board all match the BFS distances; solved board answers 0.
- `build_tables.py` recomputes a shipped table byte-for-byte (checked on
  the first group).
- Unsolvable boards are excluded by the brief; the search raises if the
  f-buckets are exhausted rather than printing an unproven number.
- `tables.txt` line wrapping: the base64 text is wrapped in long lines
  (60 lines). Re-wrapping changed no data: the inflated blob is
  byte-identical before and after (SHA-256
  1def4517cea01e9ea7b88f40506e75e364ea38a7a3c3288291b0ca5b3f640b25),
  base64 decoding ignores whitespace, and all seven public files still
  reproduce the reference answers exactly after the re-wrap.
