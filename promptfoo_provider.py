"""Lets Promptfoo call our own pipeline. One file, four modes (set in promptfooconfig.yaml):
   weak       - plain prompt, no rules, no JSON
   structured - structured prompt + Pydantic validation (Week 5)
   retrieval  - structured + examples chosen by embeddings (Week 4)
   consistent - structured, asked 3 times, majority vote on the result (Week 5)
"""
import json
from sql_engine import generate_plan, weak_sql


def call_api(prompt, options, context):
    mode = options.get("config", {}).get("mode", "structured")
    try:
        if mode == "weak":
            sql, tokens = weak_sql(prompt)
            output = json.dumps({"can_answer": True, "sql": sql})
        elif mode == "consistent":
            from self_consistency import self_consistent_plan
            plan, votes, total, tokens = self_consistent_plan(prompt)
            output = plan.model_dump_json()
        else:
            examples = None
            if mode == "retrieval":
                from retrieval import similar_examples
                examples = [e for _, e in similar_examples(prompt)]
            plan, attempts, tokens = generate_plan(prompt, examples)
            output = plan.model_dump_json()
    except Exception as e:
        return {"error": str(e)}
    return {"output": output, "tokenUsage": {"total": tokens}}