"""Week 4 task: compare 3 ways of prompting the SAME text-to-SQL system.

  weak       : short prompt, no rules, no JSON
  structured : structured prompt + 3 fixed examples + Pydantic check
  retrieval  :structured prompt + the 3 examples closest to the question (embeddings)

Run:  python task4_embeddings_sql.py """

import csv
import time

import yaml

from retrieval import similar_examples
from sql_engine import generate_plan, same_result, weak_sql

STRATEGIES = ["weak", "structured", "retrieval"]


def run_strategy(strategy, question):
    """Returns (can_answer, sql, tokens)."""
    if strategy == "weak":
        sql, tokens = weak_sql(question)
        return True, sql, tokens                 # a weak prompt has no way to refuse

    examples = None
    if strategy == "retrieval":
        examples = [example for score, example in similar_examples(question)]

    plan, attempts, tokens = generate_plan(question, examples)
    return plan.can_answer, plan.sql, tokens


def is_correct(case, can_answer, sql):
    gold_sql = case["vars"].get("gold_sql")

    if gold_sql is None:                         # this question must be refused
        return not can_answer

    if not can_answer or not sql:
        return False
    return same_result(sql, gold_sql)[0]


def main():
    with open("test_cases.yaml", encoding="utf-8") as f:
        cases = yaml.safe_load(f)

    rows = []
    for case in cases:
        question = case["vars"]["question"]
        print(f"\nQUESTION: {question}")

        print("  Closest examples (embeddings):")
        for score, example in similar_examples(question):
            print(f"    {score:.3f} | {example['question']}")

        for strategy in STRATEGIES:
            start = time.perf_counter()
            try:
                can_answer, sql, tokens = run_strategy(strategy, question)
                correct = is_correct(case, can_answer, sql)
            except Exception as e:
                sql, tokens, correct = f"error: {e}", 0, False
            seconds = round(time.perf_counter() - start, 2)

            print(f"  {strategy:<11} correct={correct}  tokens={tokens}  time={seconds}s")
            rows.append({"question": question, "strategy": strategy, "sql": sql,
                         "correct": correct, "tokens": tokens, "seconds": seconds})

    with open("week4_comparison.csv", "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print("\n===== SUMMARY =====")
    for strategy in STRATEGIES:
        mine = [r for r in rows if r["strategy"] == strategy]
        right = sum(1 for r in mine if r["correct"])
        avg_tokens = sum(r["tokens"] for r in mine) / len(mine)
        avg_seconds = sum(r["seconds"] for r in mine) / len(mine)
        print(f"{strategy:<11} correct {right}/{len(mine)}   "
              f"avg tokens {avg_tokens:.0f}   avg time {avg_seconds:.1f}s")
    print("\nSaved to week4_comparison.csv")


if __name__ == "__main__":
    main()