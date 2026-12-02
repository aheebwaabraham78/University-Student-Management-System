
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS administrators (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    email TEXT NOT NULL,
    telephone TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS lecturers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    staff_number TEXT UNIQUE NOT NULL,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    email TEXT NOT NULL,
    telephone TEXT DEFAULT '',
    department_id INTEGER,
    FOREIGN KEY(department_id) REFERENCES departments(id)
);

CREATE TABLE IF NOT EXISTS departments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    code TEXT UNIQUE NOT NULL,
    description TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS programmes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    department_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    code TEXT UNIQUE NOT NULL,
    duration_years INTEGER NOT NULL CHECK(duration_years > 0),
    FOREIGN KEY(department_id) REFERENCES departments(id)
);

CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    registration_number TEXT UNIQUE NOT NULL,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    gender TEXT NOT NULL CHECK(gender IN ('Male','Female','Other')),
    email TEXT NOT NULL,
    telephone TEXT DEFAULT '',
    date_of_birth TEXT,
    department_id INTEGER NOT NULL,
    programme_id INTEGER NOT NULL,
    year_of_study INTEGER NOT NULL CHECK(year_of_study BETWEEN 1 AND 6),
    status TEXT NOT NULL DEFAULT 'Active' CHECK(status IN ('Active','Inactive')),
    registration_date TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(department_id) REFERENCES departments(id),
    FOREIGN KEY(programme_id) REFERENCES programmes(id)
);

CREATE TABLE IF NOT EXISTS courses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_code TEXT UNIQUE NOT NULL,
    title TEXT NOT NULL,
    credit_units INTEGER NOT NULL CHECK(credit_units > 0),
    department_id INTEGER,
    programme_id INTEGER,
    lecturer_id INTEGER,
    FOREIGN KEY(department_id) REFERENCES departments(id),
    FOREIGN KEY(programme_id) REFERENCES programmes(id),
    FOREIGN KEY(lecturer_id) REFERENCES lecturers(id)
);

CREATE TABLE IF NOT EXISTS semesters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    academic_year TEXT NOT NULL,
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Closed' CHECK(status IN ('Active','Closed')),
    UNIQUE(name, academic_year)
);

CREATE TABLE IF NOT EXISTS enrolments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    course_id INTEGER NOT NULL,
    semester_id INTEGER NOT NULL,
    enrolment_date TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(student_id, course_id, semester_id),
    FOREIGN KEY(student_id) REFERENCES students(id),
    FOREIGN KEY(course_id) REFERENCES courses(id),
    FOREIGN KEY(semester_id) REFERENCES semesters(id)
);

CREATE TABLE IF NOT EXISTS results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    enrolment_id INTEGER UNIQUE NOT NULL,
    marks REAL NOT NULL CHECK(marks BETWEEN 0 AND 100),
    grade TEXT NOT NULL,
    grade_point REAL NOT NULL,
    recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(enrolment_id) REFERENCES enrolments(id)
);

CREATE TABLE IF NOT EXISTS user_accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL COLLATE NOCASE UNIQUE,
    email TEXT NOT NULL COLLATE NOCASE UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('administrator','student','lecturer')),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0,1)),
    administrator_id INTEGER UNIQUE,
    student_id INTEGER UNIQUE,
    lecturer_id INTEGER UNIQUE,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (
        (role = 'administrator' AND administrator_id IS NOT NULL AND student_id IS NULL AND lecturer_id IS NULL) OR
        (role = 'student' AND student_id IS NOT NULL AND administrator_id IS NULL AND lecturer_id IS NULL) OR
        (role = 'lecturer' AND lecturer_id IS NOT NULL AND administrator_id IS NULL AND student_id IS NULL)
    ),
    FOREIGN KEY(administrator_id) REFERENCES administrators(id),
    FOREIGN KEY(student_id) REFERENCES students(id),
    FOREIGN KEY(lecturer_id) REFERENCES lecturers(id)
);

CREATE INDEX IF NOT EXISTS idx_students_department ON students(department_id);
CREATE INDEX IF NOT EXISTS idx_enrolments_student ON enrolments(student_id);
CREATE INDEX IF NOT EXISTS idx_enrolments_course ON enrolments(course_id);
CREATE INDEX IF NOT EXISTS idx_enrolments_semester ON enrolments(semester_id);
CREATE INDEX IF NOT EXISTS idx_accounts_role ON user_accounts(role);
