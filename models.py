"""Week 5: the shape the LLM answer must have. Pydantic checks it for us."""
from typing import List, Optional
from pydantic import BaseModel, model_validator
from schema import TABLES

# words that change data: never allowed in our SQL
BAD_WORDS = ["insert", "update", "delete", "drop", "alter",
             "truncate", "create", "grant", "revoke"]


class SQLPlan(BaseModel):
    reasoning: str                  # the LLM's short thinking, step by step
    can_answer: bool                # False if the question is not about this database
    tables_used: List[str] = []     # the tables the SQL uses
    sql: Optional[str] = None       # the SQL query (None when can_answer is False)

    @model_validator(mode="after")
    def check_sql(self):
        # nothing to check if the LLM says it cannot answer
        if not self.can_answer:
            self.sql = None
            return self

        if not self.sql:
            raise ValueError("can_answer is true but sql is empty")

        sql = self.sql.strip().rstrip(";").strip()

        if ";" in sql:
            raise ValueError("only ONE SQL statement is allowed")

        if not sql.lower().startswith(("select", "with")):
            raise ValueError("sql must start with SELECT or WITH")

        # look at every word of the SQL
        words = sql.lower().replace("(", " ").replace(")", " ").replace(",", " ").split()
        for word in words:
            if word in BAD_WORDS:
                raise ValueError(f"forbidden word in sql: {word}")

        # every table the LLM mentions must really exist
        for table in self.tables_used:
            if table.lower() not in TABLES:
                raise ValueError(f"this table does not exist: {table}")

        self.sql = sql
        return self


def parse_plan(text):
    """Turn the LLM reply (text) into a checked SQLPlan.
    Raises pydantic.ValidationError if the reply is not valid."""
    text = text.strip().replace("```json", "").replace("```", "").strip()

    # keep only the part from the first { to the last }
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1:
        text = text[start:end + 1]

    return SQLPlan.model_validate_json(text)