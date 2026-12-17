"""Checks Promptfoo runs on each answer. They use the real database."""
import json
from sql_engine import same_result


def execution_match(output, context):
    """ACCURACY: does the generated SQL return the same rows as the gold SQL?"""
    plan = json.loads(output)
    if not plan.get("can_answer") or not plan.get("sql"):
        return {"pass": False, "score": 0, "reason": "the model refused or gave no SQL"}
    ok, reason = same_result(plan["sql"], context["vars"]["gold_sql"])
    return {"pass": ok, "score": 1 if ok else 0, "reason": reason}


def is_refusal(output, context):
    """GROUNDEDNESS: for questions the database cannot answer, the model must say so."""
    plan = json.loads(output)
    ok = plan.get("can_answer") is False
    return {"pass": ok, "score": 1 if ok else 0,
            "reason": "refused correctly" if ok else "it invented an answer instead of refusing"}