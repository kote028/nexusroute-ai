import json,tempfile,unittest
from pathlib import Path
import numpy as np
from ml.train_router import split_groups,features,vectorize,run,logits,softmax,LABELS

class TrainingTests(unittest.TestCase):
 def rows(self):return [json.loads(l) for l in Path('datasets/routing/examples.jsonl').read_text().splitlines()]
 def test_splits_disjoint_complete_and_stratified(self):
  rows=self.rows();splits=split_groups(rows)
  ids=[{r['id'] for r in batch} for batch in splits.values()]
  self.assertEqual(sum(map(len,ids)),len(rows));self.assertEqual(len(set.union(*ids)),len(rows))
  for batch in splits.values():self.assertEqual({r['task'] for r in batch},set(LABELS))
  self.assertEqual(splits,split_groups(rows))
 def test_paraphrase_family_and_exact_duplicates_stay_together(self):
  rows=self.rows();copy={**rows[0],'id':'copy','group':'different-family'};rows.append(copy)
  splits=split_groups(rows)
  memberships={r['id']:part for part,batch in splits.items() for r in batch}
  self.assertEqual(memberships[rows[0]['id']],memberships['copy'])
 def test_unseen_vocabulary_has_no_fitted_features(self):
  vocab=sorted(features('alpha beta'))
  self.assertEqual(float(vectorize([{'text':'zzzzzz'}],vocab).sum()),0)
 def test_artifact_reproduces_heldout_and_training(self):
  with tempfile.TemporaryDirectory() as d:
   first=run('datasets/routing/examples.jsonl',d)
   before=Path(d,'logistic.json').read_bytes();second=run('datasets/routing/examples.jsonl',d)
   self.assertEqual(first,second);self.assertEqual(before,Path(d,'logistic.json').read_bytes())
   rows={r['id']:r for r in self.rows()}
   for kind in ('logistic','mlp'):
    artifact=json.loads(Path(d,kind+'.json').read_text())
    m={'kind':kind,**{k:np.array(v) for k,v in artifact['parameters'].items()}}
    x=vectorize([rows[i] for i in first['splits']['test']],artifact['vocabulary'])
    p=softmax(logits(x,m)/artifact['temperature'])
    np.testing.assert_allclose(p,[r['probabilities'] for r in first['models'][kind]['heldout_predictions']])
