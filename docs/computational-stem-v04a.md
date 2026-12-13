# v0.4a — Retrieval repair and deterministic STEM tools

Based on v0.3b, GitHub branch `feat/conversational-ai` at `969116cdd01de8a94566cc448ddb264b2808e162`.

## Retrieval

The user's first live benchmark returned 5/12 for both BM25 and hybrid, including two correct abstentions. Retrieval averaged 666 ms. These are authored smoke queries, not an independent assessment. The original threshold/margin remain unchanged until we have real similarity scores. The evaluator now prints the first three semantic scores, their top-two margin and any curriculum concept hint. A small transparent, subject-filtered vocabulary router uses pairs of terms for familiar contexts, only when exactly one rule matches. It can correct a weak retrieval or provide a fallback. Its output is labelled `concept`, not semantic. Because these rules were motivated by the original benchmark, retesting that benchmark is regression testing, not independent evidence of generalization. Use new teacher-authored and off-topic questions before changing thresholds. No index rebuild is required: notes and embedding model did not change.

## Computational tools

In Teach mode, full-match patterns route five narrow classes of questions to exact rational arithmetic (Python's `Fraction`) and authored worked steps. They do not execute arbitrary expressions or call any AI service. Unsupported queries continue through the normal curriculum tutor. Guide and Test modes retain their previous behaviour. Both `/ask` and `/ask/stream` return `computed_locally`, a named `tool`, `model: null` and the corresponding syllabus-mapped note for supported calculations. The UI explicitly distinguishes these answers from AI-generated explanations. The router is not general-purpose symbolic algebra or autonomous LLM tool calling.

Example questions (choose subject and Teach mode):

- Mathematics: `Calculate 25% of 80`
- Mathematics: `Solve 2x + 3 = 11`
- Mathematics: `Profit percentage: cost UGX 200,000; selling UGX 260,000`
- Physics: `Density: mass 200 g; volume 100 cm3`
- Physics: `Weight: mass 5 kg; g 10 N/kg`

Units and question formats are deliberately constrained. No additional dependencies are required. The next step is broader problem extraction with validated tool arguments and independent accuracy evaluation. The full frontend build and live model tests remain local tasks.
