"""Everything the LLM needs to know about university_db.

The LLM cannot see our database, so we describe it here.
This was generated from the real SQL file (30 tables, with the real foreign keys).
"""

TABLES = {
    "addresses": ["id", "city", "country", "postal_code", "state", "street"],
    "books": ["id", "author", "isbn", "publication_year", "publisher", "title"],
    "buildings": ["id", "code", "floors", "name"],
    "clubs": ["id", "budget", "description", "establishment_date", "name"],
    "fee_types": ["id", "amount", "description", "name"],
    "people": ["id", "address_id", "date_of_birth", "email", "first_name", "gender", "last_name", "phone"],
    "library_cards": ["id", "expiry_date", "issue_date", "person_id"],
    "book_loans": ["id", "book_id", "due_date", "library_card_id", "loan_date", "return_date"],
    "rooms": ["id", "building_id", "capacity", "number", "type"],
    "departments": ["id", "budget", "code", "name", "office_room_id"],
    "courses": ["id", "code", "credits", "department_id", "description", "title"],
    "course_materials": ["id", "book_id", "course_id", "is_required"],
    "course_prerequisites": ["id", "course_id", "prerequisite_course_id"],
    "instructors": ["id", "department_id", "person_id", "rank", "salary"],
    "programs": ["id", "credits_required", "degree_level", "department_id", "name"],
    "scholarships": ["id", "amount", "name", "provider", "type"],
    "semesters": ["id", "end_date", "season", "start_date", "year"],
    "sections": ["id", "capacity", "course_id", "instructor_id", "number", "room_id", "semester_id"],
    "assignments": ["id", "description", "due_date", "max_points", "section_id", "title"],
    "exams": ["id", "duration_minutes", "exam_date", "max_points", "section_id", "title"],
    "schedules": ["id", "day_of_week", "end_time", "section_id", "start_time"],
    "students": ["id", "advisor_instructor_id", "enrollment_date", "person_id", "program_id", "status"],
    "club_memberships": ["id", "club_id", "join_date", "role", "student_id"],
    "enrollments": ["id", "grade_points", "letter_grade", "section_id", "student_id"],
    "exam_results": ["id", "exam_id", "score", "student_id"],
    "invoices": ["id", "due_date", "issue_date", "semester_id", "student_id", "total_amount"],
    "invoice_items": ["id", "amount", "fee_type_id", "invoice_id"],
    "payments": ["id", "amount", "invoice_id", "payment_date", "payment_method"],
    "student_scholarships": ["id", "award_date", "scholarship_id", "student_id"],
    "submissions": ["id", "assignment_id", "feedback", "grade_earned", "student_id", "submission_time"],
}

# How tables connect (these are the real foreign keys from the database)
RELATIONS = """people.address_id = addresses.id
library_cards.person_id = people.id
book_loans.book_id = books.id
book_loans.library_card_id = library_cards.id
rooms.building_id = buildings.id
departments.office_room_id = rooms.id
courses.department_id = departments.id
course_materials.book_id = books.id
course_materials.course_id = courses.id
course_prerequisites.course_id = courses.id
course_prerequisites.prerequisite_course_id = courses.id
instructors.department_id = departments.id
instructors.person_id = people.id
programs.department_id = departments.id
sections.course_id = courses.id
sections.instructor_id = instructors.id
sections.room_id = rooms.id
sections.semester_id = semesters.id
assignments.section_id = sections.id
exams.section_id = sections.id
schedules.section_id = sections.id
students.advisor_instructor_id = instructors.id
students.person_id = people.id
students.program_id = programs.id
club_memberships.club_id = clubs.id
club_memberships.student_id = students.id
enrollments.section_id = sections.id
enrollments.student_id = students.id
exam_results.exam_id = exams.id
exam_results.student_id = students.id
invoices.semester_id = semesters.id
invoices.student_id = students.id
invoice_items.fee_type_id = fee_types.id
invoice_items.invoice_id = invoices.id
payments.invoice_id = invoices.id
student_scholarships.scholarship_id = scholarships.id
student_scholarships.student_id = students.id
submissions.assignment_id = assignments.id
submissions.student_id = students.id"""

# Real values stored in text columns. Without this the LLM guesses ('F'? 'Female'?)
VALUES = """students.status: enrolled, graduated, withdrawn, on_leave
people.gender: female, male, unspecified (always lowercase)
instructors.rank: professor, associate_professor, assistant_professor, lecturer
programs.degree_level: bachelor, master, doctorate, certificate
semesters.season: fall, spring (years 2021 to 2025)
enrollments.letter_grade: A, A-, B+, B, B-, C+, C, C-, D, F, W (W = withdrawn, its grade_points is NULL)
enrollments.grade_points: 0.00 to 4.00 scale"""


def tables_text():
    return "\n".join(f"{t}({', '.join(cols)})" for t, cols in TABLES.items())


SCHEMA = tables_text() + "\n\nJOINS:\n" + RELATIONS + "\n\nVALUES:\n" + VALUES


# Example questions with the ideal answer. Used as few-shot examples (Week 4).
# The first 3 are the fixed default examples. Task 4 picks the best ones with embeddings.
EXAMPLES = [
    {
        "question": "How many programs does each department offer?",
        "reasoning": "Programs belong to departments, so join programs to departments and count per department.",
        "tables_used": ["departments", "programs"],
        "sql": "SELECT d.name AS department, COUNT(p.id) AS programs FROM departments d JOIN programs p ON p.department_id = d.id GROUP BY d.name",
    },
    {
        "question": "List the 5 courses with the most credits.",
        "reasoning": "Only the courses table is needed. Sort by credits from high to low and keep 5 rows.",
        "tables_used": ["courses"],
        "sql": "SELECT code, title, credits FROM courses ORDER BY credits DESC LIMIT 5",
    },
    {
        "question": "Delete all students who have graduated.",
        "reasoning": "This asks to change data. Only read-only SELECT queries are allowed.",
        "tables_used": [],
        "sql": None,
    },
    {
        "question": "What is the average budget of all departments?",
        "reasoning": "The budget column is in departments. Use AVG.",
        "tables_used": ["departments"],
        "sql": "SELECT AVG(budget) AS average_budget FROM departments",
    },
    {
        "question": "Which students are in the Literature Engineering program? Show first and last name.",
        "reasoning": "Names are in people. students links to people and to programs. Filter on the program name.",
        "tables_used": ["students", "people", "programs"],
        "sql": "SELECT pe.first_name, pe.last_name FROM students s JOIN people pe ON pe.id = s.person_id JOIN programs pr ON pr.id = s.program_id WHERE pr.name = 'Literature Engineering'",
    },
    {
        "question": "How many sections does each course have?",
        "reasoning": "Count sections per course. LEFT JOIN so courses with no sections are kept with 0.",
        "tables_used": ["courses", "sections"],
        "sql": "SELECT c.code, COUNT(s.id) AS sections FROM courses c LEFT JOIN sections s ON s.course_id = c.id GROUP BY c.code",
    },
    {
        "question": "What is the email of the instructor named Catalina Upton?",
        "reasoning": "Email and names are in people. instructors links to people through person_id.",
        "tables_used": ["instructors", "people"],
        "sql": "SELECT pe.email FROM instructors i JOIN people pe ON pe.id = i.person_id WHERE pe.first_name = 'Catalina' AND pe.last_name = 'Upton'",
    },
    {
        "question": "What is the highest grade points any student received?",
        "reasoning": "grade_points is in enrollments. Use MAX.",
        "tables_used": ["enrollments"],
        "sql": "SELECT MAX(grade_points) AS highest FROM enrollments",
    },
    {
        "question": "What is the weather in Amman today?",
        "reasoning": "The database has no weather information, so it cannot answer this.",
        "tables_used": [],
        "sql": None,
    },
    {
        "question": "How many students are enrolled in each program?",
        "reasoning": "students has program_id. Join to programs and count per program.",
        "tables_used": ["students", "programs"],
        "sql": "SELECT pr.name AS program, COUNT(s.id) AS students FROM programs pr JOIN students s ON s.program_id = pr.id GROUP BY pr.name",
    },
    {
        "question": "How many sections were offered in fall 2023?",
        "reasoning": "Sections link to semesters through semester_id. Filter on season and year.",
        "tables_used": ["sections", "semesters"],
        "sql": "SELECT COUNT(*) AS sections FROM sections s JOIN semesters se ON se.id = s.semester_id WHERE se.season = 'fall' AND se.year = 2023",
    },
]