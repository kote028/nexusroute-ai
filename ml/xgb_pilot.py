"""Compare a CPU XGBoost classifier on the frozen authored task pilot."""
import argparse
import hashlib
import json
import platform
from pathlib import Path

import numpy as np
import xgboost as xgb

from ml.train_router import LABELS, features, metrics, nll, softmax, split_groups, vectorize

DATA = Path('datasets/routing/examples.jsonl')
BASELINE = Path('experiments/training/task-pilot/report.json')
OUTPUT = Path('experiments/training/xgb-pilot')


def run(output):
    raw = DATA.read_bytes()
    baseline = json.loads(BASELINE.read_bytes())
    digest = hashlib.sha256(raw).hexdigest()
    groups = split_groups([json.loads(line) for line in raw.splitlines()])
    splits = {name: [r['id'] for r in rows] for name, rows in groups.items()}
    if splits != baseline['splits'] or digest != baseline['dataset_sha256']:
        raise ValueError('Comparison requires identical dataset and split IDs')
    vocab = sorted(set().union(*(features(r['text']) for r in groups['train'])))
    y = {name: np.array([LABELS.index(r['task']) for r in rows]) for name, rows in groups.items()}
    matrices = {name: xgb.DMatrix(vectorize(rows, vocab), label=y[name], nthread=1)
                for name, rows in groups.items()}
    params = dict(objective='multi:softprob', num_class=len(LABELS), seed=17,
                  max_depth=2, eta=0.1, tree_method='hist', device='cpu', nthread=1)
    rounds = 60
    booster = xgb.train(params, matrices['train'], num_boost_round=rounds)
    validation = booster.predict(matrices['validation'], output_margin=True).astype(float)
    temperatures = [.5, .75, 1., 1.5, 2., 3., 5.]
    temperature = min(temperatures, key=lambda t: nll(softmax(validation/t), y['validation']))
    probabilities = {name: softmax(booster.predict(m, output_margin=True).astype(float)/temperature)
                     for name, m in matrices.items()}
    scores = {name: metrics(probs, y[name]) for name, probs in probabilities.items()}
    report = dict(dataset_sha256=digest, splits=splits, labels=LABELS,
                  temperatures=temperatures, temperature=temperature,
                  parameters=params, rounds=rounds, xgboost=xgb.__version__,
                  numpy=np.__version__, python=platform.python_version(), metrics=scores,
                  heldout_predictions=[dict(id=r['id'], expected=r['task'],
                                            predicted=LABELS[int(p.argmax())], probabilities=p.tolist())
                                       for r, p in zip(groups['test'], probabilities['test'])],
                  accuracy_comparison={name: result['metrics']['test']['accuracy']
                                       for name, result in baseline['models'].items()})
    report['accuracy_comparison']['xgboost'] = scores['test']['accuracy']
    output.mkdir(parents=True, exist_ok=True)
    booster.save_model(output/'model.json')
    (output/'vocabulary.json').write_text(json.dumps(vocab)+'\n')
    (output/'report.json').write_text(json.dumps(report, indent=2)+'\n')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=OUTPUT)
    print(json.dumps(run(parser.parse_args().output)['accuracy_comparison']))
