# Experimental incident summary tags

Run start.cmd on Windows with Python 3.12, or install requirements.txt and run python launch.py. Submit a written incident summary in the dashboard. Expand the report to see Experimental summary tags. SUMMARY_TAGS=no disables this feature. MODEL_DATA is unrelated and should stay blank unless you have a separate single-category model. No provider keys required.

## Data and provenance

Source https://github.com/icco/postmortems/tree/c3aedc5933266be0e37a3e44beb35ab97af3ed7c by Nat Welch and contributors (GPL-3, see CORPUS-LICENSE). The source project uses automated enrichment and category suggestions. These are corpus annotations, not independently verified ground truth. We selected 195 summaries from 242 records, redacted and deduplicated them, keeping the first per identical processed summary. The 192 remaining records have 424 positive labels across seven tags. The model uses only summary text and keyword features computed from it. Company names determine splits, never separate predictive fields. Summaries can include facts discovered after recovery. Results cannot establish initial log diagnosis accuracy.

## Evaluation

Five-fold cross-validation groups by normalized company string (90 groups). Each report received a prediction from a model trained without its group. Multiple spellings of a company or shared incidents across companies may remain. No independent final test set. The hybrid features were tried after inspecting the text-only scores, so compare results as exploratory estimates. Final shipped weights use all 192 reports. predictions.csv lists held-out predictions by UUID. metrics.json gives unrounded values and class scores.

| Method | Entire set correct | Micro F1 | Macro F1 |
|---|---:|---:|---:|
| Per-tag majority | 5.21% | 0.435 | 0.196 |
| Keyword rules for these seven tags | 10.42% | 0.372 | 0.375 |
| TF-IDF logistic regression | 5.73% | 0.456 | 0.335 |
| TF-IDF plus keyword features, logistic regression | 6.77% | 0.511 | 0.442 |

The hybrid got 13 of 192 complete sets right. Micro F1 balances precision and recall across tag decisions. Macro F1 weights each tag equally. Individual binary decisions were 70.91% correct, including absent tags. Always saying absent scores 68.45% but retrieves nothing. The model recovered only one of 16 time-related labels. Use as prompts for human review only. These labels differ from the original routing categories, so the model does not replace them or change priorities, alerts or memory approval.

## Reproduction

Download https://codeload.github.com/icco/postmortems/zip/c3aedc5933266be0e37a3e44beb35ab97af3ed7c as corpus.zip. Run from this directory in a Python 3.12 environment with requirements.txt installed. Use a copy for rebuilding because training overwrites outputs.

1. Run python train_tags.py corpus.zip for the shipped model. This also checks that JSON inference reproduces all fitted predictions.
2. Run python -m unittest -q for app checks.
3. For the first experiment run python original.py corpus.zip in a separate copy. Its metrics are already in text_only.json.

For a future deployment, label initial symptoms using your own routing categories, reserve newer incidents for independent testing and compare against existing routing rules before changing any automated decisions.
