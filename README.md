Week 5 - Structured Outputs & Evaluation Basics

A text-to-SQL assistant for a PostgreSQL university database (30 tables, 50 students).

You ask a question in English, and the assistant answers in English.

This project continues Week 3 and also contains the Week 4 embeddings task.

How it works, from the basics

The problem. The LLM cannot see our database, and a free-text answer is hard to trust or to check by code. So we do four things: describe the database, force a strict JSON answer, check it, and run it safely.

The process starts with a question, which is converted into a prompt. The LLM generates a JSON response, Pydantic checks the response, and then the SQL query is executed. After that, the LLM explains the result and provides the final answer. If the Pydantic check fails, the error is sent back to the LLM, which retries up to a maximum of 3 times.

1. Describe the database (schema.py). The prompt contains the tables, the columns, how tables join, the real values stored in text columns (for example gender is female in lowercase), and a few solved examples.

2. Force a strict JSON answer (build_prompt in sql_engine.py). The LLM must reply with only this:

{
  "reasoning": "students has a status column, so filter for graduated and count",
  "can_answer": true,
  "tables_used": ["students"],
  "sql": "SELECT COUNT(*) AS graduated_students FROM students WHERE status = 'graduated'"
}

reasoning is the chain-of-thought: the LLM thinks before it writes the SQL.

can_answer is false for questions the database cannot answer, so the LLM refuses instead of inventing an answer.

3. Check the answer (models.py, Pydantic). It must be valid JSON, with exactly one SELECT, no INSERT / UPDATE / DELETE / DROP, and only tables that exist. If the check fails, the error is sent back to the LLM and it tries again (up to 3 times).

4. Run it safely (run_query in sql_engine.py). The connection is read-only and stops after 10 seconds. Even if a bad query got through, it could not change the data.

5. Explain the result. The LLM turns the result table into one or two plain English sentences.

6. Measure it (Promptfoo). "It looks right" is not enough, so we test many questions with known correct SQL.

Quick start

1. Install PostgreSQL and load the sample SQL file into a database named university_db.

2. Copy .env.example to .env and fill in your own values:

API_KEY: Required. Your LLM API key.

BASE_URL: Required. The LLM API URL.

CHAT_MODEL: Optional. Model name (default: gpt-5.6-luna).

DB_PASSWORD: Required. Password of your PostgreSQL user.

DB_NAME, DB_USER, DB_HOST, DB_PORT: Optional. Only if different from the defaults (university_db, postgres, localhost, 5432).

3. Run python -m venv .venv, activate it, then pip install -r requirements.txt.

4. Run python task_text_to_sql.py and ask a question. Type exit to stop.

Other commands:

Week 4 comparison: python task4_embeddings_sql.py

Self-consistency: python self_consistency.py

JSON schema and tool schema demo: python task5_schema_demo.py

Evals (needs Node.js): npx promptfoo@latest eval --no-cache, then npx promptfoo@latest view.

Files

task_text_to_sql.py: The chat app.

sql_engine.py: The pipeline: prompt, JSON check with retry, run SQL, explain.

models.py: Pydantic model that checks the LLM answer.

schema.py: Database description and prompt examples.

llm_client.py: Calls the LLM API.

test_cases.yaml: 12 test questions with the correct SQL (2 must be refused).

promptfooconfig.yaml, promptfoo_provider.py, promptfoo_assertions.py: Promptfoo evals.

retrieval.py, task4_embeddings_sql.py: Week 4: choose prompt examples with embeddings and compare prompts.

self_consistency.py: Ask 3 times and vote on the query result.

task5_schema_demo.py: JSON schema and tool schema demo.

Week 5 topics: where they are

Chain-of-thought: the reasoning field.

Self-consistency: self_consistency.py (3 answers, vote on the result of the SQL).

JSON schema: SQLPlan.model_json_schema(), printed by task5_schema_demo.py.

Tool / function schema: task5_schema_demo.py.

Strict JSON + Pydantic: models.py and generate_plan().

Evals: Promptfoo, see below.

What the evals measure

Accuracy: the generated SQL must return the same rows as the correct SQL.

Groundedness: questions the database cannot answer must be refused.

Latency: each test must finish in 30 seconds.

Cost: tokens per question (no price calculation).

Observations

Four prompt versions were compared on the same 12 questions (10 answerable, 2 must be refused).

Weak prompt: Promptfoo (last run) 8/12, task4 9/12, approximately 630 tokens per question.

Structured prompt: Promptfoo (last run) 12/12, task4 10/12, approximately 1410 tokens per question.

Structured + embeddings: Promptfoo (last run) 8/12, task4 9/12, approximately 1440 tokens per question.

Self-consistency (3 tries): Promptfoo (last run) 11/12, task4 not run, approximately 4200 to 4450 tokens per question.

Across all runs, weak scored 7 to 9 and structured scored 10 to 12.

The structured prompt beat the weak prompt in every run. The weak prompt cannot refuse (it wrote DELETE scripts for "remove all students") and it guesses values ('Graduated' and 'Spring' with capital letters returned 0 rows). The structured prompt lists the real values and has a can_answer field.

Embeddings did not help. That version failed on the same three questions in two separate runs. I did not find the reason. A guess (not tested): the example bank has only 11 examples and some matches are weak.

Self-consistency scored 11/12 against 12/12 for the structured prompt, with about three times the tokens. In this small sample it showed no gain.

Results change from run to run for the same prompt (the structured prompt got 10, 12 and 12). One run is not enough to judge a prompt.

The LLM sometimes refuses a normal question and says no question was given. I saw this at least 5 times (3 with embeddings). It is random and I did not fix it.

One test was my mistake: "How many instructors does each department have?" was ambiguous (INNER JOIN or LEFT JOIN, 8 of 14 departments have no instructors). I made the question explicit. Evals can fail because of the test, not the model.

The course API supports both a JSON schema (response_format) and tool calls. A production version could force the JSON in the API and keep Pydantic for the SQL safety checks. This is not used in the main pipeline.

Limitations

12 questions and one run per setting, so these are observations, not proof.

The prompt versions differ in more than one thing (values, rules, JSON format, examples), so the comparison does not show which part helped.

The final English sentence is not evaluated, only the SQL and the refusals.

Cost is tokens only.

The database is small, so many answers are small numbers.

Embeddings are computed locally with all-MiniLM-L6-v2.