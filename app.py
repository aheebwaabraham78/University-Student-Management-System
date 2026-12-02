from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from werkzeug.security import check_password_hash
from functools import wraps
import sqlite3

from config import Config
from database.database import DatabaseManager
from database.seed import seed
from services.managers import StudentManager, EnrolmentManager, ResultsManager
from services.accounts import create_account
from models.lecturer import Lecturer

app = Flask(__name__)
app.config.from_object(Config)
db = DatabaseManager(app.config["DATABASE"])

db.initialize()
seed(db)
db.migrate_accounts()
student_manager = StudentManager(db)
enrolment_manager = EnrolmentManager(db)
results_manager = ResultsManager(db)

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session_account_is_active():
            return redirect(url_for("login"))
        if session.get("role") != "administrator":
            abort(403)
        return view(*args, **kwargs)
    return wrapped

def session_account_is_active():
    account_id = session.get("account_id")
    role = session.get("role")
    if not account_id or role not in ("administrator", "student", "lecturer"):
        return False
    with db.connect() as con:
        account = con.execute(
            "SELECT role,is_active,student_id FROM user_accounts WHERE id=?",
            (account_id,),
        ).fetchone()
        if not account or account["role"] != role or not account["is_active"]:
            session.clear()
            return False
        if role == "student":
            student = con.execute(
                "SELECT status FROM students WHERE id=?",
                (account["student_id"],),
            ).fetchone()
            if not student or student["status"] != "Active":
                session.clear()
                return False
    return True

def role_required(role):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not session_account_is_active():
                return redirect(url_for("login", role=role))
            if session.get("role") != role:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator

@app.context_processor
def inject_admin():
    return {"admin_name": session.get("display_name", "")}

def login_page(selected_role="administrator"):
    if selected_role not in ("administrator", "student", "lecturer"):
        abort(404)
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        with db.connect() as con:
            account = con.execute(
                """SELECT u.*,a.first_name||' '||a.last_name AS admin_name,
                          s.first_name||' '||s.last_name AS student_name,s.status AS student_status,
                          l.first_name||' '||l.last_name AS lecturer_name
                   FROM user_accounts u
                   LEFT JOIN administrators a ON a.id=u.administrator_id
                   LEFT JOIN students s ON s.id=u.student_id
                   LEFT JOIN lecturers l ON l.id=u.lecturer_id
                   WHERE (u.username=? OR u.email=?) AND u.role=? AND u.is_active=1""",
                (username, username, selected_role),
            ).fetchone()
        if (account and (account["role"] != "student" or account["student_status"] == "Active")
                and check_password_hash(account["password_hash"], password)):
            session.clear()
            session.permanent = True
            session["account_id"] = account["id"]
            session["role"] = account["role"]
            session["student_id"] = account["student_id"]
            session["lecturer_id"] = account["lecturer_id"]
            session["administrator_id"] = account["administrator_id"]
            session["display_name"] = (
                account["admin_name"] if account["role"] == "administrator" else
                account["student_name"] if account["role"] == "student" else
                account["lecturer_name"]
            )
            target = {
                "administrator": "dashboard",
                "student": "student_dashboard",
                "lecturer": "lecturer_dashboard",
            }[account["role"]]
            return redirect(url_for(target))
        flash("Invalid username or password.", "danger")
    return render_template("login.html", selected_role=selected_role)

@app.route("/login", methods=["GET", "POST"])
def login():
    selected_role = request.args.get("role", "administrator")
    if request.method == "POST":
        selected_role = request.form.get("role", selected_role)
    return login_page(selected_role)

@app.route("/login/<role>", methods=["GET", "POST"])
def role_login(role):
    return login_page(role)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/")
@login_required
def dashboard():
    with db.connect() as con:
        counts = {name: con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                  for name, table in (
                      ("students","students"),("lecturers","lecturers"),("courses","courses"),
                      ("departments","departments"),("programmes","programmes"),("enrolments","enrolments"))}
        recent = con.execute("""SELECT s.registration_number,s.first_name,s.last_name,s.registration_date,
                                d.name AS department FROM students s
                                JOIN departments d ON d.id=s.department_id
                                ORDER BY s.id DESC LIMIT 5""").fetchall()
        activities = con.execute("""SELECT 'Enrolment' AS type, e.enrolment_date AS date,
                                    s.first_name || ' ' || s.last_name || ' - ' || c.title AS description
                                    FROM enrolments e JOIN students s ON s.id=e.student_id
                                    JOIN courses c ON c.id=e.course_id
                                    UNION ALL
                                    SELECT 'Result', r.recorded_at,
                                    s.first_name || ' ' || s.last_name || ': ' || r.grade
                                    FROM results r JOIN enrolments e ON e.id=r.enrolment_id
                                    JOIN students s ON s.id=e.student_id
                                    ORDER BY date DESC LIMIT 8""").fetchall()
    return render_template("dashboard.html", counts=counts, recent=recent, activities=activities)

def flash_db_error(error):
    message = str(error)
    if isinstance(error, sqlite3.IntegrityError):
        if "UNIQUE" in message:
            message = "A record with this unique value already exists."
        elif "FOREIGN KEY" in message:
            message = "The selected related record is invalid."
        else:
            message = "The submitted record violates a database rule."
    elif isinstance(error, ValueError):
        message = str(error)
    else:
        message = "The operation could not be completed."
    flash(message, "danger")

@app.route("/students")
@login_required
def students():
    search = request.args.get("q","").strip()
    status = request.args.get("status","")
    query = """SELECT s.*, d.name AS department, p.name AS programme
               FROM students s JOIN departments d ON d.id=s.department_id
               JOIN programmes p ON p.id=s.programme_id WHERE 1=1"""
    params = []
    if search:
        query += " AND (s.registration_number LIKE ? OR s.first_name LIKE ? OR s.last_name LIKE ?)"
        params += [f"%{search}%"] * 3
    if status:
        query += " AND s.status=?"; params.append(status)
    query += " ORDER BY s.id DESC"
    with db.connect() as con:
        rows = con.execute(query, params).fetchall()
    return render_template("students/list.html", rows=rows, search=search, status=status)

@app.route("/students/new", methods=["GET","POST"])
@login_required
def student_new():
    with db.connect() as con:
        departments = con.execute("SELECT * FROM departments ORDER BY name").fetchall()
        programmes = con.execute("SELECT * FROM programmes ORDER BY name").fetchall()
    if request.method == "POST":
        try:
            account_data = None
            if request.form.get("create_account") == "yes":
                account_data = {
                    "username": request.form.get("account_username"),
                    "password": request.form.get("account_password"),
                }
            student_manager.create(request.form, account_data)
            flash("Student registered successfully.", "success")
            return redirect(url_for("students"))
        except (ValueError, sqlite3.Error) as error:
            flash_db_error(error)
    return render_template("students/form.html", student=None, departments=departments, programmes=programmes)

@app.route("/students/<int:student_id>")
@login_required
def student_profile(student_id):
    with db.connect() as con:
        student = con.execute("""SELECT s.*,d.name department,p.name programme
                                 FROM students s JOIN departments d ON d.id=s.department_id
                                 JOIN programmes p ON p.id=s.programme_id WHERE s.id=?""",(student_id,)).fetchone()
        history = con.execute("""SELECT c.course_code,c.title,se.name semester,se.academic_year,
                                 r.marks,r.grade,r.grade_point
                                 FROM enrolments e JOIN courses c ON c.id=e.course_id
                                 JOIN semesters se ON se.id=e.semester_id
                                 LEFT JOIN results r ON r.enrolment_id=e.id
                                 WHERE e.student_id=? ORDER BY se.academic_year,se.name""",(student_id,)).fetchall()
    if not student:
        flash("Student not found.", "danger"); return redirect(url_for("students"))
    return render_template("students/profile.html", student=student, history=history)

@app.route("/students/<int:student_id>/edit", methods=["GET","POST"])
@login_required
def student_edit(student_id):
    with db.connect() as con:
        student = con.execute("SELECT * FROM students WHERE id=?",(student_id,)).fetchone()
        departments = con.execute("SELECT * FROM departments ORDER BY name").fetchall()
        programmes = con.execute("SELECT * FROM programmes ORDER BY name").fetchall()
    if not student:
        flash("Student not found.", "danger"); return redirect(url_for("students"))
    if request.method == "POST":
        try:
            student_manager.update(student_id, request.form)
            flash("Student details updated.", "success")
            return redirect(url_for("student_profile", student_id=student_id))
        except (ValueError, sqlite3.Error) as error:
            flash_db_error(error)
    return render_template("students/form.html", student=student, departments=departments, programmes=programmes)

@app.route("/departments", methods=["GET","POST"])
@login_required
def departments():
    if request.method == "POST":
        try:
            name=request.form["name"].strip(); code=request.form["code"].strip().upper()
            if not name or not code: raise ValueError("Department name and code are required.")
            with db.connect() as con:
                con.execute("INSERT INTO departments(name,code,description) VALUES (?,?,?)",
                            (name,code,request.form.get("description","").strip()))
            flash("Department created.", "success"); return redirect(url_for("departments"))
        except (ValueError, sqlite3.Error) as error: flash_db_error(error)
    with db.connect() as con:
        rows=con.execute("""SELECT d.*,COUNT(DISTINCT p.id) programme_count,COUNT(DISTINCT s.id) student_count
                            FROM departments d LEFT JOIN programmes p ON p.department_id=d.id
                            LEFT JOIN students s ON s.department_id=d.id GROUP BY d.id ORDER BY d.name""").fetchall()
    return render_template("departments.html", rows=rows)

@app.route("/programmes", methods=["GET","POST"])
@login_required
def programmes():
    if request.method == "POST":
        try:
            name=request.form["name"].strip(); code=request.form["code"].strip().upper()
            duration=int(request.form["duration_years"])
            if not name or not code: raise ValueError("Programme name and code are required.")
            if duration<1: raise ValueError("Programme duration must be positive.")
            with db.connect() as con:
                con.execute("INSERT INTO programmes(department_id,name,code,duration_years) VALUES (?,?,?,?)",
                            (request.form["department_id"],name,code,duration))
            flash("Programme created.","success"); return redirect(url_for("programmes"))
        except (ValueError, sqlite3.Error) as error: flash_db_error(error)
    with db.connect() as con:
        rows=con.execute("""SELECT p.*,d.name department FROM programmes p
                            JOIN departments d ON d.id=p.department_id ORDER BY d.name,p.name""").fetchall()
        departments=con.execute("SELECT * FROM departments ORDER BY name").fetchall()
    return render_template("programmes.html", rows=rows, departments=departments)

@app.route("/courses", methods=["GET","POST"])
@login_required
def courses():
    if request.method == "POST":
        try:
            code=request.form["course_code"].strip().upper()
            title=request.form["title"].strip()
            credits=int(request.form["credit_units"])
            if not code or not title: raise ValueError("Course code and title are required.")
            if credits<1: raise ValueError("Credit units must be positive.")
            with db.connect() as con:
                con.execute("""INSERT INTO courses(course_code,title,credit_units,department_id,programme_id,lecturer_id)
                               VALUES (?,?,?,?,?,?)""",(code,title,credits,request.form.get("department_id") or None,
                               request.form.get("programme_id") or None,request.form.get("lecturer_id") or None))
            flash("Course created.","success"); return redirect(url_for("courses"))
        except (ValueError, sqlite3.Error) as error: flash_db_error(error)
    with db.connect() as con:
        rows=con.execute("""SELECT c.*,d.name department,p.name programme,
                            l.first_name||' '||l.last_name lecturer
                            FROM courses c LEFT JOIN departments d ON d.id=c.department_id
                            LEFT JOIN programmes p ON p.id=c.programme_id
                            LEFT JOIN lecturers l ON l.id=c.lecturer_id ORDER BY c.course_code""").fetchall()
        departments=con.execute("SELECT * FROM departments ORDER BY name").fetchall()
        programmes=con.execute("SELECT * FROM programmes ORDER BY name").fetchall()
        lecturers=con.execute("SELECT * FROM lecturers ORDER BY last_name").fetchall()
    return render_template("courses.html",rows=rows,departments=departments,programmes=programmes,lecturers=lecturers)

@app.route("/lecturers", methods=["GET","POST"])
@login_required
def lecturers():
    if request.method=="POST":
        try:
            first=request.form["first_name"].strip(); last=request.form["last_name"].strip()
            staff=request.form["staff_number"].strip().upper(); email=request.form["email"].strip()
            if not first or not last or not staff: raise ValueError("Name and staff number are required.")
            lecturer=Lecturer(staff,first,last,email,request.form.get("telephone",""),
                              request.form.get("department_id") or None)
            with db.connect() as con:
                cursor=con.execute("""INSERT INTO lecturers(staff_number,first_name,last_name,email,telephone,department_id)
                               VALUES (?,?,?,?,?,?)""",(lecturer.staff_number,lecturer.first_name,lecturer.last_name,
                               lecturer.email,lecturer.telephone,lecturer.department_id))
                if request.form.get("create_account") == "yes":
                    create_account(
                        con, request.form.get("account_username"), lecturer.email,
                        request.form.get("account_password"), "lecturer", cursor.lastrowid,
                    )
            flash("Lecturer created.","success"); return redirect(url_for("lecturers"))
        except (ValueError,sqlite3.Error) as error: flash_db_error(error)
    with db.connect() as con:
        rows=con.execute("""SELECT l.*,d.name department FROM lecturers l
                            LEFT JOIN departments d ON d.id=l.department_id ORDER BY l.last_name""").fetchall()
        departments=con.execute("SELECT * FROM departments ORDER BY name").fetchall()
    return render_template("lecturers.html",rows=rows,departments=departments)

@app.route("/semesters", methods=["GET","POST"])
@login_required
def semesters():
    if request.method=="POST":
        try:
            name=request.form["name"].strip(); year=request.form["academic_year"].strip()
            start=request.form["start_date"]; end=request.form["end_date"]
            status=request.form["status"]
            if not name or not year or not start or not end: raise ValueError("All semester fields are required.")
            if end<start: raise ValueError("End date cannot be before start date.")
            with db.connect() as con:
                con.execute("INSERT INTO semesters(name,academic_year,start_date,end_date,status) VALUES (?,?,?,?,?)",
                            (name,year,start,end,status))
            flash("Semester created.","success"); return redirect(url_for("semesters"))
        except (ValueError,sqlite3.Error) as error: flash_db_error(error)
    with db.connect() as con:
        rows=con.execute("SELECT * FROM semesters ORDER BY academic_year DESC,start_date DESC").fetchall()
    return render_template("semesters.html",rows=rows)

@app.route("/semesters/<int:semester_id>/toggle", methods=["POST"])
@login_required
def semester_toggle(semester_id):
    with db.connect() as con:
        row=con.execute("SELECT status FROM semesters WHERE id=?", (semester_id,)).fetchone()
        if row:
            status="Closed" if row["status"]=="Active" else "Active"
            con.execute("UPDATE semesters SET status=? WHERE id=?",(status,semester_id))
    flash("Semester status updated.","success")
    return redirect(url_for("semesters"))

@app.route("/enrolments", methods=["GET","POST"])
@login_required
def enrolments():
    if request.method=="POST":
        try:
            enrolment_manager.create(request.form["student_id"],request.form["course_id"],request.form["semester_id"])
            flash("Student enrolled successfully.","success"); return redirect(url_for("enrolments"))
        except (ValueError,sqlite3.Error) as error: flash_db_error(error)
    with db.connect() as con:
        rows=con.execute("""SELECT e.id,se.name semester,se.academic_year,s.registration_number,
                            s.first_name||' '||s.last_name student,c.course_code,c.title
                            FROM enrolments e JOIN students s ON s.id=e.student_id
                            JOIN courses c ON c.id=e.course_id JOIN semesters se ON se.id=e.semester_id
                            ORDER BY e.id DESC""").fetchall()
        students=con.execute("SELECT * FROM students WHERE status='Active' ORDER BY last_name").fetchall()
        courses=con.execute("SELECT * FROM courses ORDER BY course_code").fetchall()
        semesters=con.execute("SELECT * FROM semesters WHERE status='Active' ORDER BY academic_year DESC").fetchall()
    return render_template("enrolments.html",rows=rows,students=students,courses=courses,semesters=semesters)

@app.route("/results", methods=["GET","POST"])
@login_required
def results():
    if request.method=="POST":
        try:
            results_manager.save(request.form["enrolment_id"],request.form["marks"])
            flash("Result recorded successfully.","success"); return redirect(url_for("results"))
        except (ValueError,sqlite3.Error) as error: flash_db_error(error)
    with db.connect() as con:
        enrolments=con.execute("""SELECT e.id,s.registration_number||' - '||s.first_name||' '||s.last_name||
                                  ' - '||c.course_code label
                                  FROM enrolments e JOIN students s ON s.id=e.student_id
                                  JOIN courses c ON c.id=e.course_id
                                  LEFT JOIN results r ON r.enrolment_id=e.id
                                  WHERE r.id IS NULL ORDER BY s.last_name""").fetchall()
        rows=con.execute("""SELECT r.*,e.id enrolment_id,s.registration_number,
                            s.first_name||' '||s.last_name student,c.course_code,c.title,se.name semester
                            FROM results r JOIN enrolments e ON e.id=r.enrolment_id
                            JOIN students s ON s.id=e.student_id JOIN courses c ON c.id=e.course_id
                            JOIN semesters se ON se.id=e.semester_id ORDER BY r.id DESC""").fetchall()
    return render_template("results.html",enrolments=enrolments,rows=rows)

@app.route("/reports")
@login_required
def reports():
    report=request.args.get("type","students")
    with db.connect() as con:
        if report=="departments":
            rows=con.execute("""SELECT d.name,COUNT(DISTINCT p.id) programmes,
                                COUNT(DISTINCT s.id) students FROM departments d
                                LEFT JOIN programmes p ON p.department_id=d.id
                                LEFT JOIN students s ON s.department_id=d.id GROUP BY d.id""").fetchall()
        elif report=="courses":
            rows=con.execute("""SELECT c.course_code,c.title,COUNT(e.id) enrolments
                                FROM courses c LEFT JOIN enrolments e ON e.course_id=c.id
                                GROUP BY c.id ORDER BY c.course_code""").fetchall()
        elif report=="results":
            rows=con.execute("""SELECT s.registration_number,s.first_name||' '||s.last_name student,
                                c.course_code,r.marks,r.grade,r.grade_point
                                FROM results r JOIN enrolments e ON e.id=r.enrolment_id
                                JOIN students s ON s.id=e.student_id JOIN courses c ON c.id=e.course_id
                                ORDER BY s.registration_number,c.course_code""").fetchall()
        elif report=="student":
            student_id=request.args.get("student_id")
            rows=[] if not student_id else con.execute("""SELECT s.registration_number,
                                s.first_name||' '||s.last_name student,c.course_code,c.title,
                                se.name semester,r.marks,r.grade,r.grade_point
                                FROM enrolments e JOIN students s ON s.id=e.student_id
                                JOIN courses c ON c.id=e.course_id JOIN semesters se ON se.id=e.semester_id
                                LEFT JOIN results r ON r.enrolment_id=e.id WHERE s.id=?""",(student_id,)).fetchall()
        else:
            rows=con.execute("""SELECT s.registration_number,s.first_name,s.last_name,s.gender,
                                d.name department,p.name programme,s.year_of_study,s.status,
                                s.registration_date FROM students s
                                JOIN departments d ON d.id=s.department_id
                                JOIN programmes p ON p.id=s.programme_id ORDER BY s.registration_number""").fetchall()
        students=con.execute("SELECT id,registration_number,first_name,last_name FROM students ORDER BY last_name").fetchall()
    return render_template("reports.html",report=report,rows=rows,students=students)

@app.route("/accounts")
@login_required
def user_accounts():
    with db.connect() as con:
        rows = con.execute(
            """SELECT u.id,u.username,u.email,u.role,u.is_active,
                      COALESCE(a.first_name||' '||a.last_name,
                               s.first_name||' '||s.last_name,
                               l.first_name||' '||l.last_name) AS person_name
               FROM user_accounts u
               LEFT JOIN administrators a ON a.id=u.administrator_id
               LEFT JOIN students s ON s.id=u.student_id
               LEFT JOIN lecturers l ON l.id=u.lecturer_id
               ORDER BY u.role,person_name"""
        ).fetchall()
    return render_template("accounts.html", rows=rows)

@app.route("/accounts/<int:account_id>/toggle", methods=["POST"])
@login_required
def account_toggle(account_id):
    if account_id == session.get("account_id"):
        flash("You cannot disable your own administrator account.", "danger")
        return redirect(url_for("user_accounts"))
    with db.connect() as con:
        con.execute(
            "UPDATE user_accounts SET is_active=CASE is_active WHEN 1 THEN 0 ELSE 1 END WHERE id=?",
            (account_id,),
        )
    flash("Account status updated.", "success")
    return redirect(url_for("user_accounts"))

@app.template_filter("grade_description")
def grade_description(grade):
    return {"A":"Excellent","B+":"Very Good","B":"Good","C+":"Fairly Good","C":"Fair",
            "D+":"Pass","D":"Marginal Pass","E":"Conditional Pass","F":"Fail"}.get(grade,"Not graded")

@app.route("/student")
@role_required("student")
def student_dashboard():
    student_id = session["student_id"]
    with db.connect() as con:
        student = con.execute(
            """SELECT s.*,d.name department,p.name programme
               FROM students s JOIN departments d ON d.id=s.department_id
               JOIN programmes p ON p.id=s.programme_id WHERE s.id=?""",
            (student_id,),
        ).fetchone()
        history = con.execute(
            """SELECT c.course_code,c.title,c.credit_units,se.name semester,se.academic_year,
                      r.marks,r.grade,r.grade_point
               FROM enrolments e JOIN courses c ON c.id=e.course_id
               JOIN semesters se ON se.id=e.semester_id
               LEFT JOIN results r ON r.enrolment_id=e.id
               WHERE e.student_id=? ORDER BY se.academic_year DESC,se.start_date DESC,c.course_code""",
            (student_id,),
        ).fetchall()
    if not student:
        abort(404)
    return render_template("portals/student_dashboard.html", student=student, history=history)

@app.route("/student/profile")
@role_required("student")
def student_portal_profile():
    student_id = session["student_id"]
    with db.connect() as con:
        student = con.execute(
            """SELECT s.*,d.name department,p.name programme FROM students s
               JOIN departments d ON d.id=s.department_id
               JOIN programmes p ON p.id=s.programme_id WHERE s.id=?""",
            (student_id,),
        ).fetchone()
        history = con.execute(
            """SELECT c.course_code,c.title,se.name semester,se.academic_year,
                      r.marks,r.grade,r.grade_point
               FROM enrolments e JOIN courses c ON c.id=e.course_id
               JOIN semesters se ON se.id=e.semester_id
               LEFT JOIN results r ON r.enrolment_id=e.id
               WHERE e.student_id=? ORDER BY se.academic_year,se.name""",
            (student_id,),
        ).fetchall()
    if not student:
        abort(404)
    return render_template("students/profile.html", student=student, history=history)

@app.route("/student/report")
@role_required("student")
def student_report():
    student_id = session["student_id"]
    with db.connect() as con:
        student = con.execute(
            """SELECT s.*,d.name department,p.name programme
               FROM students s JOIN departments d ON d.id=s.department_id
               JOIN programmes p ON p.id=s.programme_id WHERE s.id=?""",
            (student_id,),
        ).fetchone()
        records = con.execute(
            """SELECT c.course_code,c.title,c.credit_units,se.name semester,se.academic_year,
                      r.marks,r.grade,r.grade_point
               FROM enrolments e JOIN courses c ON c.id=e.course_id
               JOIN semesters se ON se.id=e.semester_id
               LEFT JOIN results r ON r.enrolment_id=e.id
               WHERE e.student_id=? ORDER BY se.academic_year,se.start_date,c.course_code""",
            (student_id,),
        ).fetchall()
    if not student:
        abort(404)
    return render_template("portals/student_report.html", student=student, records=records)

@app.route("/lecturer")
@role_required("lecturer")
def lecturer_dashboard():
    lecturer_id = session["lecturer_id"]
    with db.connect() as con:
        lecturer = con.execute(
            """SELECT l.*,d.name department FROM lecturers l
               LEFT JOIN departments d ON d.id=l.department_id WHERE l.id=?""",
            (lecturer_id,),
        ).fetchone()
        courses = con.execute(
            """SELECT c.id,c.course_code,c.title,c.credit_units,COUNT(DISTINCT e.id) enrolment_count,
                      COUNT(DISTINCT r.id) result_count,ROUND(AVG(r.marks),2) average_marks
               FROM courses c LEFT JOIN enrolments e ON e.course_id=c.id
               LEFT JOIN results r ON r.enrolment_id=e.id
               WHERE c.lecturer_id=? GROUP BY c.id ORDER BY c.course_code""",
            (lecturer_id,),
        ).fetchall()
    if not lecturer:
        abort(404)
    return render_template("portals/lecturer_dashboard.html", lecturer=lecturer, courses=courses)

@app.route("/lecturer/courses/<int:course_id>", methods=["GET", "POST"])
@role_required("lecturer")
def lecturer_course(course_id):
    lecturer_id = session["lecturer_id"]
    with db.connect() as con:
        course = con.execute(
            """SELECT c.*,d.name department,p.name programme
               FROM courses c LEFT JOIN departments d ON d.id=c.department_id
               LEFT JOIN programmes p ON p.id=c.programme_id
               WHERE c.id=? AND c.lecturer_id=?""",
            (course_id, lecturer_id),
        ).fetchone()
        if not course:
            abort(404)
        if request.method == "POST":
            enrolment = con.execute(
                """SELECT e.id,se.status FROM enrolments e
                   JOIN semesters se ON se.id=e.semester_id
                   WHERE e.id=? AND e.course_id=?""",
                (request.form.get("enrolment_id"), course_id),
            ).fetchone()
            if not enrolment:
                abort(404)
            if enrolment["status"] != "Active":
                flash("Marks can only be recorded or edited while the semester is active.", "danger")
            else:
                try:
                    con.commit()
                    results_manager.save(enrolment["id"], request.form.get("marks"))
                    flash("Result saved.", "success")
                    return redirect(url_for("lecturer_course", course_id=course_id))
                except (ValueError, sqlite3.Error) as error:
                    flash_db_error(error)
        students = con.execute(
            """SELECT e.id enrolment_id,s.registration_number,s.first_name,s.last_name,
                      s.year_of_study,r.marks,r.grade,se.name semester,se.academic_year,se.status semester_status
               FROM enrolments e JOIN students s ON s.id=e.student_id
               JOIN semesters se ON se.id=e.semester_id
               LEFT JOIN results r ON r.enrolment_id=e.id
               WHERE e.course_id=? ORDER BY se.academic_year DESC,s.last_name,s.first_name""",
            (course_id,),
        ).fetchall()
    return render_template("portals/lecturer_course.html", course=course, students=students)

@app.route("/lecturer/reports/<int:course_id>")
@role_required("lecturer")
def lecturer_report(course_id):
    with db.connect() as con:
        course = con.execute(
            "SELECT * FROM courses WHERE id=? AND lecturer_id=?",
            (course_id, session["lecturer_id"]),
        ).fetchone()
        if not course:
            abort(404)
        results = con.execute(
            """SELECT s.registration_number,s.first_name,s.last_name,se.name semester,
                      se.academic_year,r.marks,r.grade,r.grade_point
               FROM enrolments e JOIN students s ON s.id=e.student_id
               JOIN semesters se ON se.id=e.semester_id
               LEFT JOIN results r ON r.enrolment_id=e.id
               WHERE e.course_id=? ORDER BY se.academic_year,s.registration_number""",
            (course_id,),
        ).fetchall()
        summary = con.execute(
            """SELECT COUNT(e.id) enrolments,COUNT(r.id) graded,ROUND(AVG(r.marks),2) average_marks,
                      MIN(r.marks) minimum_marks,MAX(r.marks) maximum_marks
               FROM enrolments e LEFT JOIN results r ON r.enrolment_id=e.id
               WHERE e.course_id=?""",
            (course_id,),
        ).fetchone()
    return render_template("portals/lecturer_report.html", course=course, results=results, summary=summary)

@app.route("/account/password", methods=["GET", "POST"])
def change_password():
    if not session_account_is_active():
        return redirect(url_for("login"))
    if request.method == "POST":
        current = request.form.get("current_password", "")
        new_password = request.form.get("new_password", "")
        confirmation = request.form.get("confirm_password", "")
        with db.connect() as con:
            account = con.execute(
                "SELECT password_hash FROM user_accounts WHERE id=?",
                (session["account_id"],),
            ).fetchone()
        if not account or not check_password_hash(account["password_hash"], current):
            flash("Current password is incorrect.", "danger")
        elif len(new_password) < 10:
            flash("New passwords must be at least 10 characters.", "danger")
        elif new_password != confirmation:
            flash("New password and confirmation do not match.", "danger")
        else:
            from werkzeug.security import generate_password_hash
            with db.connect() as con:
                con.execute(
                    "UPDATE user_accounts SET password_hash=? WHERE id=?",
                    (generate_password_hash(new_password), session["account_id"]),
                )
                if session.get("administrator_id"):
                    con.execute(
                        "UPDATE administrators SET password_hash=? WHERE id=?",
                        (generate_password_hash(new_password), session["administrator_id"]),
                    )
            flash("Password changed successfully.", "success")
            return redirect(url_for("change_password"))
    return render_template("portals/change_password.html")

if __name__ == "__main__":
    app.run(debug=False)
