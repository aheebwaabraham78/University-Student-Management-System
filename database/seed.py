from werkzeug.security import generate_password_hash

def seed(database, username="admin", password="Admin@123"):
    with database.connect() as con:
        if con.execute("SELECT COUNT(*) FROM departments").fetchone()[0] == 0:
            con.execute("INSERT INTO departments(name, code, description) VALUES (?,?,?)",
                        ("Computing and Technology", "COT", "Computing and technology programmes"))
            dept_id = con.execute("SELECT id FROM departments WHERE code='COT'").fetchone()[0]
            con.execute("INSERT INTO programmes(department_id,name,code,duration_years) VALUES (?,?,?,?)",
                        (dept_id, "Bachelor of Science in Information Technology", "BSIT", 3))
            prog_id = con.execute("SELECT id FROM programmes WHERE code='BSIT'").fetchone()[0]
            con.execute("INSERT INTO lecturers(staff_number,first_name,last_name,email,department_id) VALUES (?,?,?,?,?)",
                        ("LEC001", "Samuel", "Mugisha", "samuel.mugisha@example.edu", dept_id))
            lecturer_id = con.execute("SELECT id FROM lecturers WHERE staff_number='LEC001'").fetchone()[0]
            con.execute("INSERT INTO courses(course_code,title,credit_units,department_id,programme_id,lecturer_id) VALUES (?,?,?,?,?,?)",
                        ("CSC2105", "Object Oriented Programming", 4, dept_id, prog_id, lecturer_id))
            con.execute("INSERT INTO semesters(name,academic_year,start_date,end_date,status) VALUES (?,?,?,?,?)",
                        ("Semester I", "2026/2027", "2026-08-01", "2026-12-15", "Active"))
        if con.execute("SELECT COUNT(*) FROM administrators").fetchone()[0] == 0:
            con.execute("""INSERT INTO administrators(username,password_hash,first_name,last_name,email)
                           VALUES (?,?,?,?,?)""",
                        (username, generate_password_hash(password), "System", "Administrator", "admin@example.edu"))
