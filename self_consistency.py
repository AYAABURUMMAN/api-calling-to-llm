"""Week 5: self-consistency.

Ask the LLM the same question 3 times. Run each SQL on the database and
vote on the RESULT (not on the SQL text). The most common result wins.
One wrong answer is outvoted by two right ones.

Run:  python self_consistency.py
"""
from collections import Counter

from sql_engine import clean_rows, generate_plan, run_query


def self_consistent_plan(question, examples=None, n=3):
    """Returns (winning_plan, votes_for_it, valid_answers, tokens_used)."""
    answers = []                                  # list of (result_key, plan)
    tokens = 0

    for i in range(n):
        try:
            plan, attempts, used = generate_plan(question, examples)
        except Exception:
            continue                              # a try that gives no valid JSON gets no vote
        tokens += used

        if not plan.can_answer:
            key = "REFUSE"                        # refusing is also a vote
        else:
            try:
                columns, rows = run_query(plan.sql)
                key = str(clean_rows(rows))       # the result itself is the vote
            except Exception:
                continue                          # SQL that fails gets no vote
        answers.append((key, plan))

    if not answers:
        raise ValueError(f"no valid answer in {n} tries")

    votes = Counter(key for key, plan in answers)
    best_key, best_votes = votes.most_common(1)[0]

    for key, plan in answers:
        if key == best_key:
            return plan, best_votes, len(answers), tokens


if __name__ == "__main__":
    question = input("Question: ").strip()
    plan, votes, total, tokens = self_consistent_plan(question)
    print(f"\n{votes} of {total} answers agreed on this result.")
    print("SQL:", plan.sql if plan.sql else "(the model refused)")
    print("Tokens used:", tokens)