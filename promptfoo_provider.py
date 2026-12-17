"""Lets Promptfoo call our own pipeline. One file, three modes (set in promptfooconfig.yaml):
   weak       - plain prompt, no rules, no JSON
   structured - structured prompt + Pydantic validation (Week 5)
   retrieval  - structured + examples chosen by embeddings (Week 4)
"""
import json
from sql_engine import generate_plan, weak_sql


def call_api(prompt, options, context):
    mode = options.get("config", {}).get("mode", "structured")
    try:
        if mode == "weak":
            sql, tokens = weak_sql(prompt)
            output = json.dumps({"can_answer": True, "sql": sql})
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