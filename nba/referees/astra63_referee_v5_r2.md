## Scientific Audit — GOAT-BENCH NBA `v5_clean` (v2 Revised)

**Mathematical consistency: PASS with one terminology correction.** The reported axis scores reproduce the six-axis mean (`0.6215`) and seven-axis composite (`0.6003`) within rounding precision. GT-1, GT-2, tier-weighted means, macro/micro voting rates, clip counts, and season totals are internally consistent. The reported GT-7 correlation and nominal two-sided significance are compatible. However, GT-7 is a **cross-model correlation**, not a model-macro average; the aggregation disclosure should distinguish it explicitly from GT-1..GT-6.

**Methodological honesty: PASS.** The revision adequately discloses iterative benchmark optimization, absence of held-out validation, reference-ranking provenance, unequal sampling, auditor dual role, era-dependent missingness, and GT-4 construct limitations. LOMO sensitivity materially improves interpretation of frontier scaling. The blind-versus-blind comparison appropriately contextualizes name sensitivity, although its unequal seed partitions make it an approximate rather than perfectly matched noise floor.

**Scientific scope: PASS with minor caveats.** The evidence supports descriptive agreement with the specified basketball taxonomy, not objective GOAT determination, independent generalization, or robust capability scaling. The non-LLM baselines are informative but insufficient to establish general LLM superiority: notably, the z-sum Overall correlation (`0.5394`) exceeds the LLM Overall correlation (`0.4461`). The claimed synthesis advantage should therefore remain specific to the evaluated baselines and categories.

The seven-axis composite is mathematically valid as a descriptive index, but combines task agreement with a statistically dependent meta-level association; it should remain secondary to the six-axis result.

This audit establishes internal consistency from the supplied figures, not independent verification of underlying data or execution logs.

**Overall assessment:** The revised claim is scientifically defensible as a transparent, exploratory development-benchmark report. Remaining issues concern terminology and inferential restraint rather than fundamental methodological defects.

VERDICT: ACCEPT WITH MINOR CAVEATS