"""Ask questions about university_db in plain English.

Run:  python task_text_to_sql.py
"""
import csv
from sql_engine import answer_question

WELCOME = """
Welcome! This assistant answers questions about a university database.
The database holds information about students, courses, departments,
instructors, degree programs and grades. Ask anything about this data
in plain English, and the assistant will find the answer and reply in
plain English. Type 'exit' to stop.
"""


def main():
    print(WELCOME)
    results = []                                 # every question asked in this session

    while True:
        question = input("\nYour question: ").strip()
        if question.lower() == "exit":
            break
        if question == "":
            continue

        r = answer_question(question)

        print(f"\nReasoning: {r['reasoning']}")
        print(f"SQL:       {r['sql']}")
        if r["status"] == "ok":
            print(f"Answer:    {r['answer']}")
        else:
            print(f"Status:    {r['status']}")
        print(f"(attempts: {r['attempts']}, tokens: {r['tokens']}, time: {r['seconds']}s)")

        results.append(r)

    # save everything that was asked in this session
    if results:
        with open("results.csv", "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
            writer.writeheader()
            writer.writerows(results)
        print("\nSaved to results.csv")


if __name__ == "__main__":
    main()