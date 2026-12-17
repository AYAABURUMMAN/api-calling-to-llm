"""The text-to-SQL pipeline.

question -> prompt -> LLM answers in JSON -> Pydantic checks it (retry if bad)
         -> run the SQL -> LLM explains the result in English
"""
import json
import os
import time
from decimal import Decimal

import psycopg2
from pydantic import ValidationError

from llm_client import chat, chat_with_usage, friendly_error
from models import parse_plan
from schema import EXAMPLES, SCHEMA, tables_text

DB_CONFIG = {
    "dbname": os.getenv("DB_NAME", "university_db"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", ""),
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "options": "-c statement_timeout=10000",     # stop any query longer than 10 seconds
}


# ---------- The prompt ----------

def example_answer(example):
    """Write one example in the exact JSON format we want back."""
    return json.dumps({
        "reasoning": example["reasoning"],
        "can_answer": example["sql"] is not None,
        "tables_used": example["tables_used"],
        "sql": example["sql"],
    })


def build_prompt(question, examples=None):
    """A structured prompt: role, schema, rules, output format, examples."""
    if examples is None:
        examples = EXAMPLES[:3]                  # 3 fixed examples by default

    example_text = ""
    for e in examples:
        example_text += f"Question: {e['question']}\nAnswer: {example_answer(e)}\n\n"

    return f"""You are a senior PostgreSQL data analyst.

DATABASE SCHEMA:
{SCHEMA}

RULES:
1. Use only the tables and columns in the schema above.
2. Write exactly ONE read-only SELECT query (WITH is allowed).
3. Never write INSERT, UPDATE, DELETE, DROP or any command that changes data.
4. If the question cannot be answered from this schema, or asks to change data,
   set can_answer to false and sql to null.
5. In "reasoning", think step by step first: which tables, how they join, which filters.

OUTPUT FORMAT:
Reply with ONLY one JSON object. No markdown, no text before or after it.
Keys in this order: reasoning, can_answer, tables_used, sql

EXAMPLES:
{example_text}Question: {question}
Answer:"""


def weak_sql(question):
    """A weak prompt, used only to compare in Task 4 and Promptfoo.
    Returns (sql, tokens)."""
    prompt = (f"Write a PostgreSQL query for this question.\n"
              f"Tables:\n{tables_text()}\nQuestion: {question}")
    text, usage = chat_with_usage(prompt)
    sql = text.replace("```sql", "").replace("```", "").strip()
    return sql, usage.get("total_tokens", 0)


# ---------- Step 1: question -> checked plan ----------

def generate_plan(question, examples=None, max_attempts=3):
    """Ask the LLM for JSON. If Pydantic rejects it, tell the LLM why and try again.
    Returns (plan, attempts_used, tokens_used)."""
    messages = [{"role": "user", "content": build_prompt(question, examples)}]
    tokens = 0
    last_error = ""

    for attempt in range(1, max_attempts + 1):
        text, usage = chat_with_usage(messages)
        tokens += usage.get("total_tokens", 0)

        try:
            plan = parse_plan(text)
            return plan, attempt, tokens
        except ValidationError as e:
            last_error = str(e)
            # show the LLM its own bad answer and the error, then ask again
            messages.append({"role": "assistant", "content": text})
            messages.append({
                "role": "user",
                "content": f"Your reply was rejected:\n{last_error[:600]}\n"
                           "Return ONLY the corrected JSON object.",
            })

    raise ValueError(f"no valid JSON after {max_attempts} attempts. Last error: {last_error[:200]}")


# ---------- Step 2: run the SQL ----------

def run_query(sql):
    """Run the SQL on university_db. Returns (column_names, rows)."""
    conn = psycopg2.connect(**DB_CONFIG)
    try:
        conn.set_session(readonly=True)          # the connection can never change the data
        cur = conn.cursor()
        cur.execute(sql)
        columns = [col[0] for col in cur.description]
        rows = cur.fetchall()
    finally:
        conn.close()
    return columns, rows


# ---------- Step 3: result -> plain English ----------

def table_to_text(columns, rows, limit=20):
    """Turn the result into simple text so the LLM can read it."""
    lines = [" | ".join(columns)]
    for row in rows[:limit]:                     # only the first rows, to keep the prompt short
        lines.append(" | ".join(str(value) for value in row))
    if len(rows) > limit:
        lines.append(f"... ({len(rows)} rows in total, showing the first {limit})")
    return "\n".join(lines)


def result_to_answer(question, columns, rows):
    if not rows:
        return "No data found."
    prompt = (
        "Answer the question in one or two plain English sentences, "
        "using only the data below. If the data does not contain the answer, say so.\n"
        f"Question: {question}\n\nData:\n{table_to_text(columns, rows)}"
    )
    return chat(prompt)


# ---------- Everything together ----------

def answer_question(question, examples=None):
    """The full pipeline. Always returns a dict and never crashes."""
    start = time.perf_counter()
    result = {"question": question, "reasoning": "", "sql": "", "answer": "",
              "status": "ok", "attempts": 0, "tokens": 0}

    try:
        plan, attempts, tokens = generate_plan(question, examples)
        result["reasoning"] = plan.reasoning
        result["sql"] = plan.sql or ""
        result["attempts"] = attempts
        result["tokens"] = tokens

        if not plan.can_answer:
            result["answer"] = "I can't answer this from the university database."
        else:
            columns, rows = run_query(plan.sql)
            result["answer"] = result_to_answer(question, columns, rows)
    except Exception as e:
        result["status"] = f"error: {friendly_error(e)}"

    result["seconds"] = round(time.perf_counter() - start, 2)
    return result


# ---------- Checking if an answer is correct (Task 4 and Promptfoo) ----------

def clean_rows(rows):
    """Make results comparable: numbers rounded, everything else as text, rows sorted."""
    cleaned = []
    for row in rows:
        new_row = []
        for value in row:
            if isinstance(value, (int, float, Decimal)):
                new_row.append(round(float(value), 2))
            else:
                new_row.append(str(value))
        cleaned.append(tuple(new_row))
    return sorted(cleaned, key=str)


def same_result(sql, gold_sql):
    """Does our SQL return the same rows as the correct (gold) SQL?
    Returns (True or False, reason)."""
    try:
        got = clean_rows(run_query(sql)[1])
        want = clean_rows(run_query(gold_sql)[1])
    except Exception as e:
        return False, f"SQL failed: {e}"

    if got == want:
        return True, "same result as the gold SQL"
    return False, f"expected {want[:3]} but got {got[:3]}"