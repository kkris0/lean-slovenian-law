# Lean Slovenian Law (`lean-slovenian-law`)

Formal structural verification of Slovenian legislation (**PISRS** — *Pravno-informacijski sistem Republike Slovenije*) in **Lean 4**, inspired by [`lexifina/lean-us-law`](https://github.com/lexifina/lean-us-law) and [`richardsondx/lean-canadian-law`](https://github.com/richardsondx/lean-canadian-law).

## How it works (Layer 1)

1. **Ingest (`tools/fetch_pisrs.py`):** Downloads consolidated Slovenian legal texts (**NPB** — *neuradna prečiščena besedila*) from the official PISRS API (`https://pisrs.si/extapi`, CC BY 4.0) into `data/raw/corpus.json`.
2. **Parse (`tools/parse_slovenian.py`):** Extracts structural primitives from HTML/text:
   - Articles (`1. člen`, `15.a člen`, ...) and repealed markers (`(črtan)`, `(prenehal veljati)`)
   - Subdivisions (`odstavek`, `točka`) and local quoted definitions (`»izraz« pomeni ...`)
   - Internal cross-references across Slovenian grammatical cases (*člen, člena, členu, členom*) and relative citations (*prejšnjega člena*, *naslednjega člena*, *tega člena*)
   - External references to other Slovenian acts (`ZDR-1`, `OZ`, `KZ-1`, `ZUP`, ...)
3. **Generate (`tools/generate.py`):** Writes `SiLaw/Index.lean`, sharded Lean 4 files in `Gen/*.lean`, and machine-readable summaries in `results/`.
4. **Verify (`tools/build-all.sh`):** Lean 4's kernel proves four theorems per act using `by decide`:
   - `internalFaults`: references pointing to an article that does not exist
   - `repealedRefFaults`: live articles still pointing to a `(črtan)` repealed article
   - `externalFaults`: cited external acronyms/SOPs missing from the national index
   - `defRefFaults`: referenced terms not defined locally

## Quick start

### 1. Run the Python parser, tests, and Lean generator (pilot corpus)

```bash
python3 -m unittest discover -s tests -v
python3 tools/generate.py --corpus data/samples/pilot_corpus.json
```

### 2. Install Lean 4 (`elan`) and kernel-check the generated shards

```bash
curl https://elan.lean-lang.org/elan-init.sh -sSf | sh
# Reload your shell (or add ~/.elan/bin to PATH), then:
sh tools/build-all.sh
```

### 3. Pull the real Slovenian corpus once your PISRS API token arrives

```bash
export PISRS_API_TOKEN="your-svz-token"
python3 tools/fetch_pisrs.py --inspect-spec
python3 tools/fetch_pisrs.py --limit 50
python3 tools/generate.py --corpus data/raw/corpus.json
sh tools/build-all.sh
```

## Project layout

- `SiLaw/Basic.lean` — Core Lean 4 data types (`Article`, `Act`) and decidable fault checkers (no Mathlib required)
- `SiLaw/Index.lean` — Generated national index of Slovenian legal acts (acronyms & SOP IDs)
- `Gen/` — Sharded generated Lean 4 modules with `by decide` proofs
- `tools/` — PISRS API downloader, Slovenian NPB parser, Lean generator, and build scripts
- `data/samples/` — Offline pilot corpus for development and CI tests
- `results/` — Machine-readable `counts.json` and `faults.csv`
- `tests/` — Unit tests for Slovenian statutory parsing and Lean generation
