"""Week 5: JSON schema and tool (function) schema.

1. Print the JSON schema that Pydantic builds from our SQLPlan model.
2. Try to make the API FORCE that schema, in two ways, and check the
   answer with Pydantic. If the course API does not support a way,
   the script says so (that is also a useful result).

Run:  python task5_schema_demo.py
"""
import json

import requests

import llm_client
from models import SQLPlan
from sql_engine import build_prompt

QUESTION = "How many students have graduated?"


def call_api(extra):
    """Send one request with extra fields (response_format or tools)."""
    headers = {"Authorization": f"Bearer {llm_client.API_KEY}",
               "Content-Type": "application/json"}
    body = {"model": llm_client.CHAT_MODEL,
            "messages": [{"role": "user", "content": build_prompt(QUESTION)}]}
    body.update(extra)

    r = requests.post(llm_client._chat_url(), headers=headers, json=body, timeout=60)
    r.raise_for_status()
    return r.json()["choices"][0]["message"]


def way_1_response_format(schema):
    """Ask the API to answer in JSON that matches the schema."""
    extra = {"response_format": {"type": "json_schema",
                                 "json_schema": {"name": "sql_plan", "schema": schema}}}
    return call_api(extra)["content"]


def way_2_tool_call(schema):
    """Give the API a function whose arguments are our schema, and force it to call it."""
    tool = {"type": "function",
            "function": {"name": "write_sql",
                         "description": "Return the SQL plan for the question",
                         "parameters": schema}}
    extra = {"tools": [tool],
             "tool_choice": {"type": "function", "function": {"name": "write_sql"}}}
    message = call_api(extra)
    return message["tool_calls"][0]["function"]["arguments"]    # a JSON string


def main():
    schema = SQLPlan.model_json_schema()
    print("JSON schema built by Pydantic:\n")
    print(json.dumps(schema, indent=2))

    for name, way in [("response_format (JSON schema)", way_1_response_format),
                      ("tool call (function schema)", way_2_tool_call)]:
        print(f"\n--- {name} ---")
        try:
            text = way(schema)
            plan = SQLPlan.model_validate_json(text)     # Pydantic still checks the answer
            print("Supported. Pydantic accepted the answer:")
            print("  sql:", plan.sql)
        except requests.exceptions.HTTPError as e:
            print(f"Not supported by this API: HTTP {e.response.status_code}")
            print("  ", e.response.text[:200])
        except Exception as e:
            print("Did not work:", e)


if __name__ == "__main__":
    main()