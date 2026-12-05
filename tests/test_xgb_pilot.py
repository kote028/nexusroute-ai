import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


@unittest.skipUnless(importlib.util.find_spec('xgboost'), 'requires optional CPU XGBoost environment')
class BoosterPilotTests(unittest.TestCase):
    def test_training_and_reloading_heldout_predictions(self):
        from ml.xgb_pilot import BASELINE, DATA, run, np, xgb, softmax, vectorize
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp)
            report = run(output)
            self.assertEqual(report['splits'], json.loads(BASELINE.read_text())['splits'])
            loaded = xgb.Booster(params={'nthread': 1})
            loaded.load_model(output/'model.json')
            rows = {r['id']: r for r in map(json.loads, DATA.read_text().splitlines())}
            matrix = vectorize([rows[i] for i in report['splits']['test']],
                               json.loads((output/'vocabulary.json').read_text()))
            scores = loaded.predict(xgb.DMatrix(matrix, nthread=1), output_margin=True)
            np.testing.assert_allclose(softmax(scores.astype(float)/report['temperature']),
                                       [r['probabilities'] for r in report['heldout_predictions']])
