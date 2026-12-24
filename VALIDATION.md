# Assessment validation — 24 December 2026

This is a purposive, small review of the local 500-row assessment CSV, not a labelled benchmark or an accuracy estimate. Titles and details were read together. The expected decisions below are reviewer judgments inferred from the supplied text and the requested conservative matching policy; they are **not user-supplied ground truth**. The user explicitly supplied only the L-064/L-094 match and L-008/L-009 separation checks. No seller or price difference was used to decide product identity.

## Balanced pair review

The sample contains four clear accepted pairs, four clear variant rejections, two abstentions caused by missing information, and the four previously flagged uncertain pairs. “Separate” describes both the pair matcher and the resulting group assignment. A rejection score of zero is an early-veto sentinel, not a measured text similarity.

| Listing IDs | Expected decision | Actual decision | Evidence and interpretation |
|---|---|---|---|
| L-064 / L-094 | Match (user-specified) | Match; 1.000, high | Identical Silicone Case compatible with Nexa P7 Pro; both details say Transparent shockproof cover. Seller/price differ. |
| L-023 / L-026 | Match | Match; 1.000, high | Nexa P7 Pro, Silver, 5G, 6GB RAM/128GB storage. RAM/storage labels vs bare units, reordered title, Smartphoen typo and warranty wording normalize away. Both details empty. |
| L-045 / L-139 | Match | Match; 1.000, high | Pristine QuickBoil electric kettle, 1.8L, explicit pack of 2 on both sides. Pack position, Pristinea typo, case and marketing differ. Both details empty. |
| L-073 / L-154 | Match | Match; 1.000, high | Runner 4 running shoes, Grey, UK 7. Brand omitted in one title but present in brand column; reordered words and Shoe/Shoes variation. Both details empty. |
| L-008 / L-009 | Separate (user-specified) | Separate; variant conflict | Note 11 vs Note 11 Pro; both Silver, 5G, 8GB/256GB. Shared specifications do not erase the Pro distinction. |
| L-083 / L-373 | Separate | Separate; w conflict | Mixie Pro mixer grinder, 3 jars on both sides, but 750W vs 500 Watt. Both details empty. |
| L-014 / L-076 | Separate | Separate; model conflict | Clickr M300 vs M200 Wireless Mouse; Black in title vs details. Same price is irrelevant to the model conflict. |
| L-073 / L-146 | Separate | Separate; shoe_size conflict | Trekline Runner 4 Grey UK 7 vs Grey UK 9 (the latter in details). |
| L-029 / L-033 | Uncertain identity; keep separate pending pack evidence | Separate; pack unknown on one side | Both Steel 750ml Silver insulated water bottles, but only L-033 explicitly says Pack of 2. L-029 does not prove a single item. |
| L-004 / L-335 | Uncertain condition equivalence; keep separate | Separate; condition unknown on one side | Nexa P8 Black 5G 8GB/256GB on both; L-004 says Certified Renewed, L-335 gives no condition. Missing condition does not prove new. |
| L-003 / L-335 | Uncertain | Separate; color conflict | Midnight Black vs Black; otherwise same P8 configuration. See full text below. |
| L-219 / L-391 | Uncertain | Separate; color conflict | Ocean Blue vs Blue; otherwise same P7 Pro configuration. See below. |
| L-474 / L-479 | Uncertain | Separate; color conflict | Rose Gold vs Pink Gold on Fit 2 41mm. See below. |
| L-159 / L-232 | Uncertain | Separate; similarity 0.807143 < 0.88 | QuickBoil 1.2L; Steel appears on only one listing. See below. |

The eight clear decisions agree with the reviewer expectations. Six pairs still need product/condition/pack evidence. This count is manual review coverage, separate from the heuristic confidence distribution; it does not establish dataset-wide precision or recall.

## Full text of the four flagged pairs

### L-003 / L-335

- L-003 title: `5G Smartphone Nexa P8 - 8GB 256GB | Midnight Black | Original | Sealed Pack`; details: empty.
- L-335 title: `Nexa P8 5G Smartphone (8gb + 256gb, Black)`; details: empty.

Same brand/model, network and memory. Midnight Black might be a seller expansion of Black or a distinct finish. There is no SKU or authoritative colour mapping in these records. Keep separate, uncertain; request model-specific SKU/colour evidence before aliasing.

### L-219 / L-391

- L-219 title: `NEXA P7 Pro Ocean Blue 8GB/256GB 5G Smartphone - asli product, sealed`; details: empty.
- L-391 title: `P7 Pro 5G Smartphoen (Blue, 8gb + 256gb) ✅ Fast Delivery`; details: empty.

Same brand column, model, Pro variant, network and memory. The remaining distinction is Ocean Blue/Blue. Repetition of this pattern elsewhere would not itself prove equivalence. Keep separate, uncertain; require model-specific colour evidence.

### L-474 / L-479

- L-474 title: `Kairo Fit 2 Smartwatch`; details: `Rose Gold; 41mm`.
- L-479 title: `Kairo Fit 2 Smartwatch (41mm, Pink Gold)`; details: empty.

Same Fit 2 model and 41mm size. Rose Gold and Pink Gold can denote different finishes or seller synonyms. No distinguishing SKU or finish evidence is present. Keep separate, uncertain; do not introduce a universal gold-colour alias.

### L-159 / L-232

- L-159 title: `Pristine QuickBoil Steel Electric Kettle (1.2L) - Best Price`; details: empty.
- L-232 title: `Pristine QuickBoil Electric Kettle (Latest 2026 Model)`; details: `1.2L`.

Both have 1200ml capacity and the QuickBoil family. Steel remains an identity token, while the other listing leaves material unspecified. Token overlap is 3/4; combined similarity is 0.807143. This is insufficient identity support, not an explicit material conflict. Steel might be descriptive or identify a separate construction/model. Keep separate, uncertain; inspect a manufacturer model/SKU or construction specification before changing the rule. Dropping material words globally would risk merging genuinely different products.

No confirmed matcher error was established by this review, so no matching rule or threshold was changed. Synthetic confidence tests were added; no real listing IDs were embedded in matching logic or unit fixtures.

## Confidence audit

A pair must first pass conflict checks and the acceptance thresholds (token Jaccard >=0.60 and weighted similarity >=0.88). An accepted pair receives **high** if its weighted similarity is >=0.97, both brand/category fields are populated, and the extracted attribute dictionaries are equal. Other accepted pairs receive **review**, including an exact identity match with a known attribute missing on one side. Equality is not completeness: attributes missing from both sides still compare equal.

A duplicate group is high only when **every within-group pair** is high; otherwise it is review. Singleton groups are excluded from the CLI confidence breakdown. Early rejections also carry the internal default `Comparison.confidence='review'`, but are not accepted review pairs and are not counted as review duplicate groups. Scores returned by early vetoes are zero sentinels. The CLI counts groups, not pairs or listings.

Actual coverage: **129 high duplicate groups containing 434 listings**, **0 review duplicate groups**, and **66 singleton listings excluded from confidence counts**. All **622 within-group pairs** have score 1.0, equal normalized identity tokens and equal extracted attributes; all have populated brand/category. Normalization removes the observed wording differences before scoring, and conservative vetoes/thresholds exclude the close variants. This explains the all-high result without assuming perfect correctness.

Among the 129 duplicate groups, all members lack explicit condition in 124 groups, pack quantity in 120, a digit-bearing model token in 35, and a recognized colour in 15. These categories overlap. Shared omissions and unsupported attributes can hide differences even in high groups. For example, the high groups containing L-003 and L-335 remain separate from each other; high internal agreement does not settle the uncertain relationship between them.

For exact membership, `groups.csv` maps every listing to its group. Every group occurring more than once is high in this run; groups occurring once are unlabelled. Synthetic tests exercise high with shared unknowns, review with one-sided missing colour, review with accepted fuzzy identity, and propagation of a review pair to group confidence. Confidence counts are not manual review outcomes or calibrated probabilities.

Exact high-group coverage is listed below as numeric suffixes after `G-`; ranges are inclusive. There are no review-group IDs. Other IDs between G-0001 and G-0195 are singletons.

```text
0001-0018, 0022-0025, 0027-0040, 0042-0043, 0045-0053, 0055-0062,
0064, 0066-0073, 0075-0077, 0080-0087, 0089-0091, 0093, 0095-0096,
0098-0100, 0103-0105, 0107-0112, 0114-0116, 0118-0120, 0122-0125,
0130-0131, 0135-0136, 0139-0140, 0142, 0145, 0147-0153, 0156-0160,
0165-0166, 0170-0171, 0177, 0182
```
