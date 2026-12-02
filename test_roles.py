import sqlite3
from contextlib import closing
from werkzeug.security import check_password_hash


PASSWORD = "StrongTestPass9"


def register_student(client, registration, username, email):
    return client.post("/students/new", data={
        "registration_number": registration,
        "first_name": username.title(),
        "last_name": "Learner",
        "gender": "Other",
        "email": email,
        "department_id": "1",
        "programme_id": "1",
        "year_of_study": "1",
        "status": "Active",
        "create_account": "yes",
        "account_username": username,
        "account_password": PASSWORD,
    })


def create_lecturer_account(client, staff_number, username, email):
    return client.post("/lecturers", data={
        "staff_number": staff_number,
        "first_name": username.title(),
        "last_name": "Lecturer",
        "email": email,
        "department_id": "1",
        "create_account": "yes",
        "account_username": username,
        "account_password": PASSWORD,
    })


def test_administrator_login_and_existing_portal(client, login):
    response = client.get("/")
    assert response.status_code == 200
    with client.session_transaction() as browser_session:
        assert browser_session["role"] == "administrator"
        assert browser_session["administrator_id"] == 1


def test_student_account_creation_and_login_redirect(client, login, app):
    response = register_student(client, "TEST/1001", "student1001", "student1001@example.edu")
    assert response.status_code == 302
    with closing(sqlite3.connect(app.config["DATABASE"])) as con:
        account = con.execute(
            "SELECT role,student_id,password_hash FROM user_accounts WHERE username='student1001'"
        ).fetchone()
        assert account[0] == "student"
        assert account[1] is not None
        assert check_password_hash(account[2], PASSWORD)
    client.get("/logout")
    response = client.post("/login/student", data={
        "username": "student1001", "password": PASSWORD,
    })
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/student")
    assert client.get("/student").status_code == 200


def test_lecturer_account_creation_and_login_redirect(client, login, app):
    response = create_lecturer_account(
        client, "STAFF2001", "lecturer2001", "lecturer2001@example.edu",
    )
    assert response.status_code == 302
    with closing(sqlite3.connect(app.config["DATABASE"])) as con:
        account = con.execute(
            "SELECT role,lecturer_id,password_hash FROM user_accounts WHERE username='lecturer2001'"
        ).fetchone()
        assert account[0] == "lecturer"
        assert account[1] is not None
        assert check_password_hash(account[2], PASSWORD)
    client.get("/logout")
    response = client.post("/login/lecturer", data={
        "username": "lecturer2001", "password": PASSWORD,
    })
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/lecturer")
    assert client.get("/lecturer").status_code == 200


def test_invalid_credentials_do_not_create_session(client):
    response = client.post("/login/student", data={
        "username": "not-a-user", "password": "wrong-password",
    })
    assert response.status_code == 200
    with client.session_transaction() as browser_session:
        assert "account_id" not in browser_session


def test_roles_cannot_open_another_role_portal(client, login):
    register_student(client, "TEST/1002", "student1002", "student1002@example.edu")
    client.get("/logout")
    client.post("/login/student", data={"username": "student1002", "password": PASSWORD})
    assert client.get("/").status_code == 403
    assert client.get("/lecturer").status_code == 403
    assert client.get("/students").status_code == 403


def test_student_can_only_view_their_own_records(client, login):
    register_student(client, "TEST/1003", "student1003", "student1003@example.edu")
    register_student(client, "TEST/1004", "student1004", "student1004@example.edu")
    client.get("/logout")
    client.post("/login/student", data={"username": "student1003", "password": PASSWORD})
    response = client.get("/student/profile")
    assert b"Student1003 Learner" in response.data
    assert b"Student1004 Learner" not in response.data
    assert client.get("/students/2").status_code == 403


def test_lecturer_only_sees_assigned_courses(client, login):
    create_lecturer_account(client, "STAFF2002", "lecturer2002", "lecturer2002@example.edu")
    client.get("/logout")
    client.post("/login/lecturer", data={"username": "lecturer2002", "password": PASSWORD})
    with client.application.app_context():
        from app import db
        with db.connect() as con:
            lecturer_id = con.execute(
                "SELECT id FROM lecturers WHERE staff_number='STAFF2002'"
            ).fetchone()["id"]
            con.execute("UPDATE courses SET lecturer_id=? WHERE course_code='CSC2105'", (lecturer_id,))
            con.execute(
                "INSERT INTO courses(course_code,title,credit_units,department_id) VALUES (?,?,?,?)",
                ("UNASSIGNED1", "Unassigned Course", 3, 1),
            )
            unassigned_id = con.execute(
                "SELECT id FROM courses WHERE course_code='UNASSIGNED1'"
            ).fetchone()["id"]
    dashboard = client.get("/lecturer")
    assert b"CSC2105" in dashboard.data
    assert b"Unassigned Course" not in dashboard.data
    assert client.get(f"/lecturer/courses/{unassigned_id}").status_code == 404
    assert client.get(f"/lecturer/reports/{unassigned_id}").status_code == 404


def test_lecturer_can_enter_marks_for_assigned_course(client, login, app):
    register_student(client, "TEST/1005", "student1005", "student1005@example.edu")
    from app import db
    with db.connect() as con:
        con.execute(
            "INSERT INTO enrolments(student_id,course_id,semester_id) VALUES (1,1,1)"
        )
    create_lecturer_account(client, "STAFF2003", "lecturer2003", "lecturer2003@example.edu")
    with db.connect() as con:
        lecturer_id = con.execute(
            "SELECT id FROM lecturers WHERE staff_number='STAFF2003'"
        ).fetchone()["id"]
        con.execute("UPDATE courses SET lecturer_id=? WHERE id=1", (lecturer_id,))
    client.get("/logout")
    client.post("/login/lecturer", data={"username": "lecturer2003", "password": PASSWORD})
    response = client.post(
        "/lecturer/courses/1",
        data={"enrolment_id": "1", "marks": "77"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    with closing(sqlite3.connect(app.config["DATABASE"])) as con:
        result = con.execute("SELECT marks,grade FROM results WHERE enrolment_id=1").fetchone()
        assert result == (77.0, "B+")


def test_student_password_change(client, login):
    register_student(client, "TEST/1006", "student1006", "student1006@example.edu")
    client.get("/logout")
    client.post("/login/student", data={"username": "student1006", "password": PASSWORD})
    response = client.post("/account/password", data={
        "current_password": PASSWORD,
        "new_password": "NewStrongPass10",
        "confirm_password": "NewStrongPass10",
    })
    assert response.status_code == 302
    client.get("/logout")
    assert client.post("/login/student", data={
        "username": "student1006", "password": "NewStrongPass10",
    }).status_code == 302


def test_administrator_can_disable_student_login(client, login, app):
    register_student(client, "TEST/1007", "student1007", "student1007@example.edu")
    with closing(sqlite3.connect(app.config["DATABASE"])) as con:
        account_id = con.execute(
            "SELECT id FROM user_accounts WHERE username='student1007'"
        ).fetchone()[0]
    response = client.get("/accounts")
    assert b"student1007" in response.data
    client.post(f"/accounts/{account_id}/toggle")
    client.get("/logout")
    response = client.post("/login/student", data={
        "username": "student1007", "password": PASSWORD,
    })
    assert response.status_code == 200
    with client.session_transaction() as browser_session:
        assert "account_id" not in browser_session


def test_disabling_account_revokes_existing_session(client, login, app):
    register_student(client, "TEST/1009", "student1009", "student1009@example.edu")
    student_client = app.test_client()
    student_client.post("/login/student", data={
        "username": "student1009", "password": PASSWORD,
    })
    with closing(sqlite3.connect(app.config["DATABASE"])) as con:
        account_id = con.execute(
            "SELECT id FROM user_accounts WHERE username='student1009'"
        ).fetchone()[0]
    client.post(f"/accounts/{account_id}/toggle")
    response = student_client.get("/student")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login?role=student")


def test_lecturer_cannot_edit_results_after_semester_closes(client, login):
    register_student(client, "TEST/1008", "student1008", "student1008@example.edu")
    from app import db
    with db.connect() as con:
        con.execute("INSERT INTO enrolments(student_id,course_id,semester_id) VALUES (1,1,1)")
        con.execute("UPDATE semesters SET status='Closed' WHERE id=1")
    create_lecturer_account(client, "STAFF2004", "lecturer2004", "lecturer2004@example.edu")
    with db.connect() as con:
        lecturer_id = con.execute(
            "SELECT id FROM lecturers WHERE staff_number='STAFF2004'"
        ).fetchone()["id"]
        con.execute("UPDATE courses SET lecturer_id=? WHERE id=1", (lecturer_id,))
    client.get("/logout")
    client.post("/login/lecturer", data={"username": "lecturer2004", "password": PASSWORD})
    response = client.post(
        "/lecturer/courses/1",
        data={"enrolment_id": "1", "marks": "75"},
    )
    assert b"only be recorded or edited while the semester is active" in response.data
    with db.connect() as con:
        assert con.execute("SELECT COUNT(*) FROM results").fetchone()[0] == 0


def test_existing_administrator_account_migrates_and_data_persists(app):
    from app import db
    with db.connect() as con:
        account = con.execute(
            "SELECT role,administrator_id FROM user_accounts WHERE username='admin'"
        ).fetchone()
        assert account["role"] == "administrator"
        assert account["administrator_id"] == 1
        assert con.execute("SELECT COUNT(*) FROM courses WHERE course_code='CSC2105'").fetchone()[0] == 1


def test_additive_migration_preserves_existing_administrator(tmp_path):
    from database.database import DatabaseManager
    from database.seed import seed
    from werkzeug.security import generate_password_hash

    legacy_path = tmp_path / "legacy-university.db"
    with closing(sqlite3.connect(legacy_path)) as con:
        con.execute("""CREATE TABLE administrators (
            id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL, first_name TEXT NOT NULL, last_name TEXT NOT NULL,
            email TEXT NOT NULL, telephone TEXT DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
        con.execute(
            """INSERT INTO administrators(username,password_hash,first_name,last_name,email)
               VALUES (?,?,?,?,?)""",
            ("legacyadmin", generate_password_hash("LegacyPassword9"), "Legacy", "Admin", "legacy@example.edu"),
        )
        con.commit()
    legacy_db = DatabaseManager(str(legacy_path))
    legacy_db.initialize()
    seed(legacy_db)
    legacy_db.migrate_accounts()
    with legacy_db.connect() as con:
        preserved = con.execute(
            "SELECT username,password_hash FROM administrators WHERE username='legacyadmin'"
        ).fetchone()
        linked = con.execute(
            "SELECT role,administrator_id FROM user_accounts WHERE username='legacyadmin'"
        ).fetchone()
        assert preserved["username"] == "legacyadmin"
        assert check_password_hash(preserved["password_hash"], "LegacyPassword9")
        assert linked["role"] == "administrator"
        assert linked["administrator_id"] == 1


def test_migration_adds_account_status_to_earlier_role_schema(tmp_path):
    from database.database import DatabaseManager
    from database.seed import seed

    database = DatabaseManager(str(tmp_path / "earlier-role-schema.db"))
    database.initialize()
    with database.connect() as con:
        con.execute("DROP TABLE user_accounts")
        con.execute("""CREATE TABLE user_accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL,
            administrator_id INTEGER UNIQUE,
            student_id INTEGER UNIQUE,
            lecturer_id INTEGER UNIQUE,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
    seed(database)
    database.migrate_accounts()
    with database.connect() as con:
        columns = {row["name"] for row in con.execute("PRAGMA table_info(user_accounts)")}
        account = con.execute(
            "SELECT username,is_active FROM user_accounts WHERE username='admin'"
        ).fetchone()
        assert "is_active" in columns
        assert account["is_active"] == 1
