# CPU XGBoost task classifier

The pilot uses the frozen 28 training, 14 validation and 14 held-out examples from the original authored task dataset. A run aborts if the dataset hash or split IDs differ from the earlier logistic and MLP comparison. The vocabulary comes from training prompts. The booster uses 60 fixed rounds, depth 2, seed 17 and one CPU thread. Validation NLL selects the temperature from the original calibration grid.

| Model | Held-out correct | Accuracy |
|---|---:|---:|
| Logistic regression | 6/14 | 42.86% |
| One-hidden-layer MLP | 6/14 | 42.86% |
| XGBoost | 3/14 | 21.43% |

XGBoost's multiclass Brier score was 0.856 and five-bin ECE was 0.158. Fourteen examples provide little evidence about generalization. Labels describe task categories. Preference prediction, inference quality, and cost reduction require separate measurements.

Run from the repository root on Linux x86-64 with Python 3.13.

```sh
python3.13 -m venv /tmp/nexus-xgb-pilot
/tmp/nexus-xgb-pilot/bin/pip install -r ml/requirements-xgb.txt
/tmp/nexus-xgb-pilot/bin/python -m ml.xgb_pilot
/tmp/nexus-xgb-pilot/bin/python -m unittest tests.test_xgb_pilot -v
```

The report records splits, data hash, validation temperature, predictions, confusion matrices and reliability bins. model.json is the XGBoost model file. vocabulary.json preserves its feature order.
