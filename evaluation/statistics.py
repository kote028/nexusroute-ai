"""Small dependency-free statistical and replay utilities."""
import random


def percentile(values, q):
    if not values:
        raise ValueError('empty sample')
    ordered = sorted(values)
    index = (len(ordered) - 1) * q
    lo = int(index)
    hi = min(lo + 1, len(ordered) - 1)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (index - lo)


def bootstrap_mean(values, seed=42, replicates=500):
    if not values or replicates < 1:
        raise ValueError('nonempty sample and positive replicates required')
    rng = random.Random(seed)
    means = [sum(rng.choices(values, k=len(values))) / len(values) for _ in range(replicates)]
    return [percentile(means, .025), percentile(means, .975)]


def paired_difference(left, right, **kwargs):
    if len(left) != len(right):
        raise ValueError('paired samples must have equal lengths')
    differences = [a - b for a, b in zip(left, right)]
    return {'mean': sum(differences) / len(differences), 'ci95': bootstrap_mean(differences, **kwargs)}


def pareto_frontier(rows):
    """Maximize quality, minimize cost and latency. Preserve equal points."""
    def dominates(a, b):
        av = (a['quality'], -a['cost'], -a['latency'])
        bv = (b['quality'], -b['cost'], -b['latency'])
        return all(x >= y for x, y in zip(av, bv)) and any(x > y for x, y in zip(av, bv))
    return [r for r in rows if not any(dominates(other, r) for other in rows)]


def replay(records, policy):
    """Full-information replay only; missing alternative responses are never imputed."""
    observed = []
    missing = 0
    for row in records:
        model = policy(row['features'])
        if model not in row['outcomes']:
            missing += 1
        else:
            observed.append(row['outcomes'][model])
    return {'outcomes': observed, 'missing_counterfactuals': missing,
            'coverage': len(observed) / len(records) if records else 0,
            'warning': 'Observed subset may be selection-biased; no causal policy value claim.'}
