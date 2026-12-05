# Learned routing pilot
Actual NumPy softmax logistic regression and a one-hidden-layer tanh neural network are trained by:

```sh
pip install -r ml/requirements.txt
python -m ml.train_router
python -m unittest tests.test_training -v
```

The original MIT-licensed task-classification pilot contains 56 manually authored examples across seven task categories. Before splitting, connected groups combine same-family examples, normalized duplicates and word-set Jaccard similarity >=0.65. Stratified group splitting uses seed 17: 28 training, 14 validation and 14 held-out examples, all classes represented in each split. No template expansion is used. Vocabulary fitting uses training only; character trigrams and word presence are L2-normalized per document. The lexical check cannot certify absence of semantic paraphrases; manual group review remains necessary for a larger corpus.

Training configuration is fixed in source. Models receive 700 full-batch optimization steps. Logistic regression learning rate is 0.8; MLP has 24 tanh units and learning rate 0.4; both use weight penalty 0.001. Validation negative log likelihood selects temperature from a fixed grid. Validation NLL also chooses which model is preferred. Held-out data is evaluated only after these choices; it never tunes features, weights or temperature.

Artifacts in experiments/training/task-pilot/ contain complete vocabulary and parameters, calibrated temperature, dataset SHA256, split IDs, versions, confusion matrices, five-bin reliability tables, multiclass Brier scores and per-example held-out probabilities. These permit inference reproduction without pickle or model downloads. Model files are data, never executable code.

Measured held-out classification accuracy is **6/14 (42.86%) for both models**. Logistic calibrated multiclass Brier score is approximately 0.701 and ECE 0.128; MLP approximately 0.744 and 0.116. Read report.json for exact values. This is a very small convenience dataset; reliability bins are sparse and these scores do not establish production performance. A larger independently reviewed public/licensed task dataset is still required.

This is task classification only. Neither query difficulty nor strong-versus-cheap LLM preference has been supervised. No LLM quality improvement, inference savings, RouteLLM reproduction or gateway deployment is claimed. The optional CPU XGBoost comparison scored 3/14 on these same held-out IDs. Reproduction and calibration results are in experiments/training/xgb-pilot/README.md. Semantic embeddings and learned preference calibration also remain future requirements.
