# cause-of-death-coding

Historical Cause-of-Death Coding

This project explores how modern language models handle noisy, archaic
medical text from historical mortality records. The task is to classify
cause-of-death phrases written in inconsistent, vernacular language into
broad disease categories, using a held-out evaluation set and a strong
fuzzy dictionary baseline for comparison.

Historical death records are full of lexical drift, misspellings, and
short-form phrases that do not map cleanly to modern clinical vocabulary.
The problem is not just coding accuracy, but robustness when the surface
form is unfamiliar and no exact dictionary entry exists.

The work focuses on a practical question in applied AI: when does semantic
reasoning help, and when do simpler retrieval-based methods still outperform
it? The results show that fuzzy matching remains highly effective on
familiar historical terms, while model-based reasoning provides a clear
advantage on rarer or more novel cases where direct lookup fails.

This project combines historical text analysis, benchmark design, and
careful model evaluation, and it is a useful example of applied NLP where
simple baselines remain surprisingly competitive.

## Why this matters

Historical mortality data are often written by untrained observers in
vernacular language, which makes them difficult to standardize and compare
across time. Reliable coding of these strings matters for research in
population health, historical epidemiology, and the reconstruction of
patterns that are otherwise lost in non-standard wording.

This project treats that challenge as an applied classification task with
real evaluation pressure: not just whether a model can guess a chapter,
but whether it helps in the cases where dictionary-based methods break.

## What I built

- A historical cause-of-death classification benchmark built on ICD-10
  chapter labels.
- A deterministic held-out evaluation split for fair comparison.
- A fuzzy dictionary baseline that performs nearest-neighbour matching from
  historical strings to known entries.
- A model-based approach evaluated against the same benchmark, including a
  harder subset of novel historical terms.

## Key result

The preregistered test failed. A fuzzy char-3gram dictionary lookup
reaches 0.707 accuracy on 300 held-out strings. Claude Sonnet 5, given
only the string and the chapter list, reaches 0.667. The kill criterion
asked for 0.757.

Part of that gap is an artefact of the label list. It offered the models
an Injury chapter that ICD10h never uses as a primary code, so the
dictionary can never emit it and can never get it wrong. Sonnet used it
15 times. Fold Injury into External cause and Sonnet reaches 0.713
against 0.707 (exact McNemar p=0.92). A tie, and still a fail.

The preregistered secondary endpoint goes the other way. On the 33
strings with no close dictionary neighbour (best similarity < 0.5) the
dictionary falls to 0.364 and Sonnet holds 0.758 (+0.39, paired CI
0.21 to 0.58). n is small and the paired tests were added afterwards.
Five repeated Sonnet runs on these 33 give 0.727 to 0.758 (SD 0.017),
so this is not sampling luck.
Moving the cut to 0.4 or 0.6 keeps the direction (+0.69 at n=16, +0.20
at n=69) but not the size, so +0.39 should be quoted together with its
cut.

What to actually use: the routed hybrid. Dictionary when the best
similarity is at least 0.5, Sonnet otherwise. 0.750 (CI 0.70 to 0.80),
+0.043 over the dictionary alone (paired CI 0.02 to 0.07), no tuning.
Its gain is the HARD gain spread over 300 strings, not separate
evidence, and it would need a bigger tail set to firm up.

## Task

Classify a historical English cause-of-death string into one of roughly 20
ICD-10 chapters. The dataset is the ICD10h historical coding scheme
(CC-BY), and the evaluation compares a majority baseline, a fuzzy
char-3gram dictionary lookup, and a modern language-model approach.

The project emphasizes not only overall accuracy, but also how performance
changes on the harder subset of novel historical terms, where direct lookup
is weak and generalization becomes more important.

## Preprint

Published on Zenodo: [doi.org/10.5281/zenodo.24834490](https://doi.org/10.5281/zenodo.24834490).
The source is in `paper/` (`main.tex`, `refs.bib`, figures). Every
number in it is recomputed from the cached outputs by
`src/analysis_paper.py`, which also writes `outputs/paper_stats.json`.

Beyond `results_stating.md` the preprint reports every headline under
both scorings (preregistered labels, Injury folded), the HARD comparison
at cuts 0.4/0.5/0.6, a bootstrap CI for the routed hybrid, and an error
analysis: a third of Sonnet's errors are ICD10h coding conventions
rather than medical errors.

## Use of AI tools

The research question, the preregistration, the benchmark design, the code
that runs the experiments and the experimental runs themselves are the
author's own work. Claude (Anthropic) was used as an assistant to draft and
revise the manuscript, to write the analysis script that recomputes the
reported statistics from the cached model outputs, to prepare the figures,
and to review the repository code. The author checked every number against
the cached outputs, edited the text, and takes full responsibility for the
content. One of the evaluated systems, Claude Sonnet 5, comes from the same
vendor as the assistant; the evaluated outputs were produced by the released
runner scripts in separate print-mode sessions with tools disabled, not in
the sessions used for writing assistance.

## Repository layout

- Problem definition and preregistered protocol: `problem_statement.md`
- Data provenance and licensing: `data-licences.md` (code: MIT, see `LICENSE`)
- Evaluation results and verdict: `results_stating.md`
- Preprint source and figures: `paper/`
- Source code: `src/`
- Model outputs, cached probes, and derived statistics: `outputs/`

## Run it

```
python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
# data: ICD10h historic strings (CC-BY) from
#   https://www.repository.cam.ac.uk/items/5e006e8c-a78a-4693-b851-aabbdc08755f
#   -> data/raw/icd10h_strings.txt
ollama pull qwen2.5:14b

cd src
python prepare.py
python baseline.py                    # majority + fuzzy (run first)
python score.py local && python score.py comm
python probe.py
python report.py
python analysis_paper.py            # exploratory stats + figures for paper/
python variance.py comm 5 --subset hard   # run-to-run variation (k=5 repeats); needs claude.ai login, unset ANTHROPIC_API_KEY
```

Note on the memorization probe: the 2026-08-09 run received empty
responses from the CLI for all 30 items, so `probe_summary.json` reports
it as inconclusive rather than as a clean zero. See `results_stating.md`.

This project is designed to be a clear, evidence-based benchmark rather than
an AI demo: the goal is to understand where retrieval methods remain strong,
where model-based reasoning adds real value, and where the benchmark still
needs more data before strong claims are justified.
