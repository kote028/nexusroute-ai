"""Original synthetic arithmetic dataset v1, licensed under project MIT license.
No external benchmark data, training data, or trained models are involved.
"""
import hashlib
import random


def generate(count=5000, seed=20261204):
    if count < 1 or count > 100000:
        raise ValueError('count must be 1..100000')
    rng = random.Random(seed)
    seen = set()
    while len(seen) < count:
        a, b = rng.randrange(1, 100000), rng.randrange(1, 100000)
        op = rng.choice(['+', '-', '*'])
        prompt = f'Calculate {a} {op} {b}'
        if prompt in seen:
            continue
        seen.add(prompt)
        answer = a + b if op == '+' else a - b if op == '-' else a * b
        yield {'id': hashlib.sha256(prompt.encode()).hexdigest()[:16],
               'prompt': prompt, 'answer': str(answer), 'category': 'arithmetic',
               'operator': op}
