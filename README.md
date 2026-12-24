# Tech Ahir Duplicate Listing Finder

## Quick demo

With Python 3.12+ and uv available, run from the repository root using the six fully synthetic listings included in this repo:

```powershell
uv run python -m duplicate_listing_finder --input examples/listings_demo.csv --output groups.csv
```

**Expected demo results:** 6 listings, 4 product groups, 2 duplicate groups, and 2 singletons. DEMO-001/DEMO-002 match despite word order, case and memory formatting differences; DEMO-003/DEMO-004 match with reordered words and equivalent 1 L/1000 ml units. DEMO-005 (X1 Pro) stays separate from the X1 base model, and DEMO-006 (X2) is also a singleton. These are demo results, separate from the 500-row assessment results below.

This command overwrites `groups.csv`. To preserve an existing assessment output, change `--output` to a temporary path outside the repository. The synthetic input is included in Git; the root assessment input and `groups.csv` remain ignored.

## Setup and run

Requires Python 3.12+ and uv. From the repository root:

```powershell
uv sync
uv run python -m duplicate_listing_finder --input listings.csv --output groups.csv
uv run python -m unittest discover -s tests -v
```

No third-party runtime dependencies. Input is UTF-8 CSV with columns `id,seller,brand,category,title,details,price`; empty details are supported. The output contains only `id,group_id`, in input order. Both assessment CSV files are ignored by Git.

Place the assessment `listings.csv` in the repository root; it is intentionally not distributed in this public repository. Python 3.12.12 in `.venv` was used for validation. `uv sync` installs the project environment described by `pyproject.toml` and `uv.lock`. Standard CSV quoting supports commas and newlines inside quoted fields. Missing required columns, blank IDs, duplicate IDs, malformed records and file errors produce a clear error and nonzero exit status. ID whitespace is trimmed before uniqueness checks. Existing output is overwritten; input and output must be different paths.

## Output format

`groups.csv` is a UTF-8, comma-separated CSV with exactly two columns and a header:

```csv
id,group_id
L-001,G-0001
L-002,G-0002
L-003,G-0003
```

These are the first three rows of the actual output. There is one row per input listing, in the original input order. Duplicate listings share a group ID; every singleton has its own ID. Group IDs are sequential `G-0001` style strings (at least four digits), assigned by deterministic ID-sorted grouping. They are batch identifiers, not durable catalog product IDs. Scores, confidence and source fields are not added to this file.

## Matching assumptions

Matching normalizes case, punctuation, word order, common unit formats, a small spelling correction list, and seller marketing phrases. Brand/category disagreements and extracted model, variant, colour, size, capacity, wattage, condition, or pack disagreements veto a match. Seller and price are ignored. Remaining identity tokens use 60% token Jaccard similarity and 40% sorted-text sequence similarity, with a combined threshold of 0.88 and token overlap of at least 0.60.

Missing attributes remain unknown. Unlabelled two-value smartphone memory pairs are interpreted as smaller RAM plus larger storage; explicit RAM/storage labels retain their roles. For condition and pack quantity, an explicit value on only one side causes abstention: an unspecified listing is not assumed new or single-pack. Renewed and refurbished are treated alike; sealed packaging does not override explicit condition. A described identity without a variant suffix is treated as the base model, so Pro/Lite/Max/Slim variants stay separate. Colour shades are preserved: Black/Midnight Black and Pink Gold/Rose Gold may be aliases, but are not assumed equivalent. These choices favor conservative splits and need domain validation.

Every pair within a group must pass, preventing contradictory transitive merges. Greedy placement uses strongest weakest-pair similarity, with stable ID-based tie breaks; it is deterministic even if input is reordered, though adding/removing listings can change groups and sequential group IDs.

Confidence is a heuristic for the weakest pair: **high** requires similarity >=0.97, identical extracted attributes, and known brand/category; **review** means the group passes the matching thresholds with weaker similarity or incomplete attribute agreement. Unknown attributes shared by both rows can still receive high confidence. Neither label is measured accuracy or a calibrated probability. The CLI reports duplicate groups by confidence, plus total groups and singletons.

## Actual results and validation

The 24 December 2026 run on the supplied dataset produced:

| Metric                             |    Result |
| ---------------------------------- | --------: |
| Input listings / output rows       | 500 / 500 |
| Distinct product groups            |       195 |
| Groups with multiple listings      |       129 |
| Listings in those duplicate groups |       434 |
| Singleton groups / listings        |   66 / 66 |
| High-confidence duplicate groups   |       129 |
| Review-confidence duplicate groups |         0 |

Counts are unchanged from the first version. All 622 pairs within duplicate groups have identical normalized identities and extracted attributes and score 1.0. That explains the all-high result; it does not establish that every grouping is correct. In particular, 124 duplicate groups lack explicit condition on all members and 120 lack explicit pack quantity. Unknowns shared by both sides do not reduce this confidence label. Singletons and rejected pairs are excluded from the duplicate-group confidence counts.

The 11 synthetic unit tests pass, covering formatting duplicates, close variants, unknown specifications, condition/pack abstention, singleton handling, indirect-merge prevention, deterministic output, CSV validation, and both confidence labels. Full-data checks confirm all 500 IDs appear exactly once, in input order, with exactly the required output columns. Repeated CLI runs produce byte-identical output, reversing input preserves group membership, and every within-group pair passes the matcher. `git check-ignore listings.csv groups.csv` confirms both CSV files remain ignored.

[VALIDATION.md](VALIDATION.md) records 14 reviewed pairs with expected decisions, actual decisions and evidence, including the full titles/details for the four flagged pairs. Four clear duplicates and four clear variant non-matches agree with the review expectations. L-064/L-094 match and L-008/L-009 stay separate as requested. The remaining six cases need evidence: the four flagged colour/material ambiguities and two condition/pack abstentions. Except for the two user-specified checks, expectations are reviewer judgments from the text, not user-provided labels. This small purposive sample is not a measured accuracy estimate. No matching rules were changed on ambiguous evidence.

## Limitations

This baseline uses quadratic comparisons and keeps the batch in memory. The attribute vocabulary and spelling corrections are limited; unrecognized specifications remain text and may be missed or cause splits. Extracted attribute agreement is not a verified SKU match. Material descriptors and colour shades can cause false splits; stripping them without product-specific evidence could cause false merges. Missing condition/pack values deliberately cause abstention when only one side specifies them. Missing variant suffixes are treated as base models, which can split incomplete descriptions. Brand typos in the brand column are not corrected. Contradictory attributes within a single listing are not separately validated.

Greedy complete-link grouping prevents known pairwise conflicts but does not find an optimal partition, and incomplete listings can fit more than one group. Stable tie-breaking resolves these cases mechanically. Adding or removing data can change membership and sequential IDs. Thresholds and confidence have not been calibrated against an independently labelled benchmark. Human-reviewed model/SKU evidence is needed to resolve the flagged cases.

## Scaling to 20 million existing listings and 100,000 new listings per day

- **Candidate indexing:** Normalize the existing catalog once with versioned extraction rules. Build inverted indexes using brand/category, model tokens and structured variant attributes, with fallback lexical or approximate-neighbor retrieval for missing/typo fields. Retrieve a bounded candidate set instead of comparing each new listing with 20 million records; measure candidate recall on labelled examples.
- **Incremental matching:** Process the 100,000 daily arrivals and listing edits through an idempotent queue, updating only affected index entries and candidate neighborhoods. Reuse cached normalized records, deduplicate ingestion events, and support bounded micro-batches plus replayable backfills when rules change.
- **Safe group updates:** Use durable product IDs and transactional/version-checked membership updates. Preserve attribute provenance and validate a candidate against all relevant existing members or equivalent conflict summaries before admission. Never merge groups solely through a bridging match; route incompatible or uncertain joins to review and support audited splits/rollback.
- **Storage and capacity:** Store raw listings, normalized attributes, index references and membership separately; partition work by stable catalog keys while providing cross-partition fallback retrieval. Load-test candidate fan-out, hot brands, peak arrival bursts and rule migrations; scale workers from measured throughput and latency rather than assuming the current quadratic batch can grow unchanged.
- **Human review and calibration:** Maintain a stratified labelled set covering categories, rare variants, new products and hard negatives. Calibrate thresholds and confidence separately from manual outcomes, prioritize ambiguous joins for review, and version approved model-specific aliases without turning one observed pair into a global rule.
- **Monitoring:** Track queue lag, indexing freshness, candidate recall, sampled false merges/splits, confidence distribution, unknown-attribute rates, group-size jumps and drift by category/seller. Alert on anomalous merges or distribution shifts, retain decision explanations and rule versions, and deploy changes through shadow comparisons with rollback.
