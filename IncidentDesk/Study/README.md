# Two independent incident triage benchmarks

These are standalone experiments. Neither model estimates the seven historical postmortem tags or proves a root cause. No live system changes were made.

## Run on Windows

Extract, open a terminal in Study, and use Python 3.12. Load only trusted joblib files, as they can execute code.

```
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe predict.py ticket "Cannot access the shared network folder"
.venv\Scripts\python.exe predict.py incident sample.json
```

For reproduction run fetch.py, compare.py and extra.py in order with the same interpreter. Source data are downloaded separately and checked against hashes.txt. compare.py writes scores, predictions, confusion matrices and the validation-selected pipelines. extra.py saves the additional test-leading model for exploration. The .json files list sizes in order of training, validation, refit and final test. Confusion rows are actual classes, columns are predictions. Fixed settings, one split per task, validation accuracy followed by macro F1 for ties. Six algorithms and one majority baseline. No guarantee of generalization to new organizations.

## Ticket category

Leonardo Santiago Benitez Pereira (2022), Classification of IT Support Tickets, https://doi.org/10.5281/zenodo.7648117 via https://huggingface.co/datasets/tasksource/it-support-tickets (CC BY 4.0). The source includes multilingual support requests. Retained the authors' split. Case-folded and normalized whitespace and numbers for matching, kept first occurrence per key within each partition and excluded keys already in training from test. Related templates can still overlap. 2,229 original records yielded 947 training and 519 test examples. Stratified validation on 190 of 947, then refit on 947. Word and character TF-IDF fitted only on training partitions.

Linear SVM won validation and test. 413/519 correct. Fileservice recall 108/114, Active Directory 18/42. No novel EOL text survived filtering in test. Macro F1 for SVM averages six observed classes. The trained pipeline has seven outputs. Treat EOL as unvalidated.

## Future reassignment

Amaral, Fantinato & Peres (2018), Incident management process enriched event log, https://doi.org/10.24432/C57S4H (CC BY 4.0). 141,712 events from 24,918 ServiceNow incidents. 22,900 began in New or Active state with zero reassignments. Predict any subsequent increase in reassignment_count, including analyst changes. One row per incident sorted by first update and modification number. Only the ten early fields shown in sample.json are used. Weekdays start Monday at 0. One-hot encoding ignores unfamiliar values. Anonymous company-specific codes require mapping before external use.

Training ended before April 21, 2016. Validation began April 21 and ended before May 11. Refit on all eligible cases whose last recorded update preceded May 11. Test on cases first seen from May 11 onward. Excluded 2,313 cases crossing the final cutoff to avoid training with future outcomes. This selection can underrepresent longer cases. Treat recorded histories as complete. The training majority was reassigned, while 61.50% of later test cases stayed unchanged. Compare against that simple no-change heuristic as well as the training majority.

Logistic regression led validation (66.01%) and is incidents.joblib. Extra Trees (extra.joblib) scored 16 additional correct test predictions. The test lead is exploratory and needs fresh validation. No calibrated probabilities or automated actions.

Both sources are licensed under https://creativecommons.org/licenses/by/4.0/ . Processing and modifications are described above. Source authors do not endorse these models.
