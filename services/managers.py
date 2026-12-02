import sqlite3
from models.student import Student
from models.lecturer import Lecturer
from models.enrolment import Enrolment
from models.result import Result

class StudentManager:
    def __init__(self, db):
        self.db = db

    def create(self, data, account_data=None):
        student = Student(data["registration_number"], data["first_name"], data["last_name"],
                          data["gender"], data["email"], data.get("telephone",""),
                          data.get("date_of_birth",""), data["department_id"],
                          data["programme_id"], data["year_of_study"], data.get("status","Active"))
        with self.db.connect() as con:
            con.execute("""INSERT INTO students(registration_number,first_name,last_name,gender,email,
                         telephone,date_of_birth,department_id,programme_id,year_of_study,status)
                         VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                        (student.registration_number, student.first_name, student.last_name,
                         student.gender, student.email, student.telephone, student.date_of_birth,
                         student.department_id, student.programme_id, student.year_of_study, student.status))
            if account_data:
                from services.accounts import create_account
                student_id = con.execute(
                    "SELECT id FROM students WHERE registration_number=?",
                    (student.registration_number,),
                ).fetchone()["id"]
                create_account(
                    con, account_data.get("username"), student.email,
                    account_data.get("password"), "student", student_id,
                )

    def update(self, student_id, data):
        student = Student(data["registration_number"], data["first_name"], data["last_name"],
                          data["gender"], data["email"], data.get("telephone",""),
                          data.get("date_of_birth",""), data["department_id"],
                          data["programme_id"], data["year_of_study"], data.get("status","Active"))
        with self.db.connect() as con:
            con.execute("""UPDATE students SET registration_number=?,first_name=?,last_name=?,gender=?,
                         email=?,telephone=?,date_of_birth=?,department_id=?,programme_id=?,
                         year_of_study=?,status=? WHERE id=?""",
                        (student.registration_number, student.first_name, student.last_name,
                         student.gender, student.email, student.telephone, student.date_of_birth,
                         student.department_id, student.programme_id, student.year_of_study,
                         student.status, student_id))
            con.execute(
                "UPDATE user_accounts SET email=? WHERE student_id=?",
                (student.email.lower(), student_id),
            )

class EnrolmentManager:
    def __init__(self, db):
        self.db = db

    def create(self, student_id, course_id, semester_id):
        Enrolment(student_id, course_id, semester_id)
        with self.db.connect() as con:
            semester = con.execute("SELECT status FROM semesters WHERE id=?", (semester_id,)).fetchone()
            if not semester:
                raise ValueError("The selected semester does not exist.")
            if semester["status"] != "Active":
                raise ValueError("Enrolment is not allowed in a closed semester.")
            con.execute("INSERT INTO enrolments(student_id,course_id,semester_id) VALUES (?,?,?)",
                        (student_id, course_id, semester_id))

class ResultsManager:
    def __init__(self, db):
        self.db = db

    def save(self, enrolment_id, marks):
        result = Result(enrolment_id, marks)
        with self.db.connect() as con:
            if not con.execute("SELECT 1 FROM enrolments WHERE id=?", (enrolment_id,)).fetchone():
                raise ValueError("The selected enrolment does not exist.")
            con.execute("""INSERT INTO results(enrolment_id,marks,grade,grade_point)
                           VALUES (?,?,?,?)
                           ON CONFLICT(enrolment_id) DO UPDATE SET marks=excluded.marks,
                           grade=excluded.grade,grade_point=excluded.grade_point,
                           recorded_at=CURRENT_TIMESTAMP""",
                        (result.enrolment_id, result.marks, result.grade, result.grade_point()))
