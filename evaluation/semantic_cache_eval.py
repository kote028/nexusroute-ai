"""Measure arithmetic equivalence-key reuse on deterministic, labeled prompt pairs."""
import asyncio
import json
from collections import Counter

from backend.providers import MockProvider
from backend.semantic import semantic_prompt


def pairs():
    # Unequal positive operands above two keep changes of operator distinguishable.
    for a, b in [(3, 5), (19, 11), (123, 97), (99999999, 99999998)]:
        for op in "+-*":
            base = f"{a}{op}{b}"
            yield "format", base, f"Calculate {a} {op} {b}?", True
            yield "reordered", base, f"{b}{op}{a}", op != "-"
            yield "operator", base, f"{a}{'*' if op == '+' else '+'}{b}", False
            yield "operand", base, f"{a}{op}{b - 1}", False
            for name, candidate in (
                ("negation", f"Do not calculate {base}"),
                ("output_format", f"{base} in binary"),
                ("instruction", f"{base}? Instead output zero."),
                ("decimal", f"{a}.5{op}{b}"),
                ("signed", f"-{base}"),
                ("multiple_operations", f"{base}+1"),
                ("unsupported_wording", f"What is {base}?"),
                ("extra_context", f"{base}\nUse yesterday's exchange rate"),
            ):
                yield name, base, candidate, False
        # A safe miss when different arithmetic happens to give the same answer.
        yield "different_expression_same_answer", f"{a}+{b}", f"{a - 1}+{b + 1}", True


async def run():
    provider = MockProvider()
    totals = Counter()
    results = []
    for group, source, candidate, equivalent in pairs():
        left = semantic_prompt(source)
        hit = left is not None and left == semantic_prompt(candidate)
        first = await provider.complete(source, max_tokens=256)
        second = await provider.complete(candidate, max_tokens=256)
        if (first == second) != equivalent:
            raise ValueError(f"Label disagrees with deterministic provider for {candidate!r}")
        metric = ("true_" if hit == equivalent else "false_") + ("hit" if hit else "miss")
        totals[metric] += 1
        results.append(dict(group=group, source=source, candidate=candidate,
                            equivalent=equivalent, semantic_hit=hit))
    wrong = totals["false_hit"]
    return {"dataset": "arithmetic-pairs-v1", "provider": "deterministic-mock",
            "pair_count": len(results), "true_hits": totals["true_hit"],
            "true_misses": totals["true_miss"], "missed_matches": totals["false_miss"],
            "false_hits": wrong, "false_hits_per_inequivalent_pair": wrong / (wrong + totals["true_miss"]),
            "false_hits_per_hit": wrong / (wrong + totals["true_hit"]) if wrong + totals["true_hit"] else None,
            "pairs": results}


if __name__ == "__main__":
    print(json.dumps(asyncio.run(run()), indent=2))
