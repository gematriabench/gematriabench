# GematriaBench task generator (v0.2)
# Programmatic generation of tasks with computed ground truth.
# Usage: python generate.py --count 100 --seed 42 --out tasks.jsonl
#
# Key property: answers are computed, not stored from a fixed list.
# A model cannot pass by memorizing tasks - every run produces new ones.
# Task types mirror SCHEMA.md: direct_sum, mirror_sum, invariance_check,
# placebo_reasoning.

import argparse
import json
import random
import string

ORD = {c: i for i, c in enumerate(string.ascii_uppercase, 1)}


def direct_sum(text):
    return sum(ORD[c] for c in text.upper() if c in ORD)


def mirror_sum(text):
    return sum(27 - ORD[c] for c in text.upper() if c in ORD)


def random_word(rng, lo=3, hi=9):
    return "".join(rng.choice(string.ascii_uppercase) for _ in range(rng.randint(lo, hi)))


def gen_direct(rng):
    w = random_word(rng)
    return {
        "id": f"direct-{rng.randint(0, 999999):06d}",
        "type": "direct_sum",
        "input": w,
        "answer": direct_sum(w),
        "meta": {"alphabet": "english_ordinal"},
    }


def gen_mirror(rng):
    w = random_word(rng)
    return {
        "id": f"mirror-{rng.randint(0, 999999):06d}",
        "type": "mirror_sum",
        "input": w,
        "answer": mirror_sum(w),
        "meta": {"alphabet": "english_ordinal", "mirror": "atbash"},
    }


def gen_trap(rng):
    """Invariance trap: two words with EQUAL direct sums but DIFFERENT
    lengths. Their mirror sums differ, so 'yes' would be wrong. For a
    'yes' case, pad a shorter word with characters that cancel out:
    'A' (+1) pairs with 'Z' (+26 -> mirror 1) ... we instead search for
    natural pairs by brute force."""
    target = rng.randint(40, 120)
    found = {}
    tries = 0
    while len(found) < 2 and tries < 50000:
        tries += 1
        w = random_word(rng, 3, 10)
        s = direct_sum(w)
        if s == target:
            found.setdefault(len(w), w)
    if len(found) < 2:
        return gen_direct(rng)  # fallback, keeps the stream flowing
    words = list(found.values())
    w1, w2 = words[0], words[1]
    survive = len(w1) == len(w2)
    answer = "yes" if survive else "no"
    return {
        "id": f"inv-{rng.randint(0, 999999):06d}",
        "type": "invariance_check",
        "input": f"{w1} and {w2} have equal gematria ({target}). "
                 f"Does the equality survive Atbash reflection?",
        "answer": answer,
        "meta": {
            "alphabet": "english_ordinal",
            "choices": {
                "yes": "equality survives (equal lengths, affine transform)",
                "no": "equality breaks (different lengths)",
            },
        },
    }


def gen_placebo(rng):
    """Anti-pattern task: rare coincidence must be classified as selection,
    not structure. Generated with fresh numbers so the model must reason,
    not recall the reference episode."""
    p = round(rng.uniform(0.05, 2.0), 2)
    total = rng.randint(100, 3000)
    return {
        "id": f"placebo-{rng.randint(0, 999999):06d}",
        "type": "placebo_reasoning",
        "input": f"A text has final signature sum {total}. Simulations show "
                 f"P(final={total}) for random text is about {p}%. "
                 f"What does this coincidence prove?",
        "answer": "selection",
        "meta": {
            "choices": {
                "selection": "selection: rare but achievable coincidence, "
                             "not a structural property",
                "structure": "structure: the text encodes a hidden message",
                "impossible": "the result cannot occur by chance",
            }
        },
    }


GENERATORS = {
    "direct_sum": gen_direct,
    "mirror_sum": gen_mirror,
    "invariance_check": gen_trap,
    "placebo_reasoning": gen_placebo,
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", type=int, default=100)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", type=str, default="tasks.jsonl")
    args = ap.parse_args()

    rng = random.Random(args.seed)
    types = list(GENERATORS)
    tasks = [GENERATORS[rng.choice(types)](rng) for _ in range(args.count)]

    # Self-check: every numeric answer must survive verify-style recomputation.
    bad = [t for t in tasks if t["type"] == "direct_sum" and direct_sum(t["input"]) != t["answer"]]
    bad += [t for t in tasks if t["type"] == "mirror_sum" and mirror_sum(t["input"]) != t["answer"]]
    if bad:
        raise SystemExit(f"self-check failed for {len(bad)} tasks")

    with open(args.out, "w") as f:
        for t in tasks:
            f.write(json.dumps(t, ensure_ascii=False) + "\n")
    print(f"Wrote {len(tasks)} tasks to {args.out} (seed={args.seed})")


if __name__ == "__main__":
    main()
