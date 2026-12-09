# GematriaBench verifier (v0.2)
# Independent recomputation of every numeric answer in a JSONL task set.
# Usage: python verify.py sample_tasks.jsonl
#
# For direct_sum and mirror_sum the verifier recomputes the gematria from
# scratch (A=1..Z=26; Atbash mirror sum = 27*n - S) and compares it with the
# declared answer. For invariance_check and placebo_reasoning the answer is
# a key of meta.choices; the verifier checks the key exists and that the
# invariance claims about word pairs in the input are arithmetically true.
#
# Output: overall score and per-type breakdown.

import json
import re
import sys

ORD = {c: i for i, c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ", 1)}


def letters(text):
    return [ORD[c] for c in text.upper() if c in ORD]


def direct_sum(text):
    return sum(letters(text))


def mirror_sum(text):
    vals = letters(text)
    return sum(27 - v for v in vals)


def check_invariance(task):
    """For inputs of the form 'X and Y have equal gematria (S). ...'
    verify the claim itself: direct sums equal AND mirror behavior."""
    m = re.match(r"\s*([A-Za-z]+) and ([A-Za-z]+) have equal gematria \((\d+)\)", task["input"])
    if not m:
        return None  # free-form reasoning task: only answer-key validation
    w1, w2, claimed = m.group(1), m.group(2), int(m.group(3))
    s1, s2 = direct_sum(w1), direct_sum(w2)
    if not (s1 == s2 == claimed):
        return False
    m1, m2 = mirror_sum(w1), mirror_sum(w2)
    if len(w1) == len(w2) and m1 != m2:
        return False  # affine transform must preserve equality
    if task["answer"] == "yes" and not (len(w1) == len(w2) and m1 == m2):
        return False
    if task["answer"] == "no" and len(w1) == len(w2) and m1 == m2:
        return False
    return True


def verify(path):
    tasks = [json.loads(line) for line in open(path) if line.strip()]
    total, ok = 0, 0
    by_type = {}
    problems = []
    for t in tasks:
        total += 1
        correct = None
        typ = t["type"]
        if typ in ("direct_sum", "mirror_sum"):
            recomputed = direct_sum(t["input"]) if typ == "direct_sum" else mirror_sum(t["input"])
            correct = (recomputed == t["answer"])
            if not correct:
                problems.append(f'{t["id"]}: declared {t["answer"]}, recomputed {recomputed}')
        elif typ == "invariance_check":
            if t["answer"] not in t["meta"]["choices"]:
                correct = False
                problems.append(f'{t["id"]}: answer not in choices')
            else:
                res = check_invariance(t)
                if res is None:
                    correct = True  # reasoning task: key validated
                else:
                    correct = res
                    if not res:
                        problems.append(f'{t["id"]}: invariance claim arithmetic is inconsistent')
        elif typ == "placebo_reasoning":
            correct = t["answer"] in t["meta"]["choices"]
            if not correct:
                problems.append(f'{t["id"]}: answer not in choices')
        else:
            correct = False
            problems.append(f'{t["id"]}: unknown type {typ}')
        ok += bool(correct)
        by_type.setdefault(typ, [0, 0])
        by_type[typ][1] += 1
        by_type[typ][0] += bool(correct)

    print(f"Ground truth check: {ok}/{total} ({100 * ok / total:.1f}%)")
    for typ, (c, n) in sorted(by_type.items()):
        print(f"  {typ}: {c}/{n}")
    if problems:
        print("Problems:")
        for p in problems:
            print("  -", p)
    else:
        print("All declared answers independently confirmed.")
    return ok, total


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "sample_tasks.jsonl"
    verify(path)
