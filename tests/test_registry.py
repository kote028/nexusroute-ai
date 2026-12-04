import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
from backend.registry import ModelSpec, ModelRegistry


def spec(**kw):
    return ModelSpec(**dict(id='test',provider='openai',input_price_microusd_per_million=3,output_price_microusd_per_million=7,**kw))


class RegistryTests(unittest.TestCase):
    def test_exact_rounding(self):
        m=spec()
        self.assertEqual(m.cost(0,0),0)
        self.assertEqual(m.cost(1,1),1)
        self.assertEqual(m.cost(1000000,1000000),10)
        self.assertEqual(m.cost(333334,0),2)

    def test_reject_numeric_coercion(self):
        m=spec()
        for field in ['context_window','input_price_microusd_per_million','output_price_microusd_per_million']:
            for value in [True,1.5,'10',-1]:
                with self.subTest(field=field,value=value),self.assertRaises(ValueError): replace(m,**{field:value})
        for value in [True,-1,1.1]:
            with self.assertRaises(ValueError):m.cost(value,1)

    def test_capabilities_and_metadata(self):
        m=spec()
        for values in [dict(capabilities=['unknown']),dict(modalities=['unknown']),dict(capabilities=['chat','chat']),dict(available='true'),dict(historical_score=1.01),dict(observed_latency_ms=float('nan')),dict(historical_score=True)]:
            with self.subTest(values=values), self.assertRaises(ValueError):replace(m,**values)

    def test_defaults_and_context(self):
        with patch.dict('os.environ',{},clear=True): registry=ModelRegistry.load()
        m=registry.get('mock-small')
        self.assertTrue(m.simulation)
        self.assertEqual(m.estimate('é',1),3)
        with self.assertRaises(ValueError):m.estimate('a'*8192,1)

    def test_duplicates_and_filter(self):
        m=spec()
        with self.assertRaises(ValueError):ModelRegistry([m,m])
        r=ModelRegistry([m,replace(m,id='other',available=False)])
        self.assertEqual(r.compatible(),[m])
        self.assertEqual(r.compatible(capabilities=['json_schema']),[])

    def test_file_and_env(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'models.json'
            path.write_text(json.dumps({'models':[spec().as_dict()]}))
            with patch.dict('os.environ',{'NEXUS_MODEL_REGISTRY':str(path)}):
                self.assertEqual(ModelRegistry.load().get('test'),spec())
            data=spec().as_dict();data['api_key']='never-print-this'
            path.write_text(json.dumps({'models':[data]}))
            with self.assertRaises(ValueError):ModelRegistry.load(path)
            path.write_text('{"models":[],"models":[]}')
            with self.assertRaises(ValueError):ModelRegistry.load(path)

    def test_mock_label_required(self):
        with self.assertRaises(ValueError):replace(spec(),provider='mock')
