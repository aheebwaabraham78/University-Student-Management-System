# UNIVERSITY STUDENT MANAGEMENT SYSTEM

This Flask and SQLite application manages students, lecturers, departments, programmes, courses, semesters, enrolments, examination results and academic reports.

## Setup on Windows

```powershell
cd "C:\Users\LINCOLN GADGETS\Desktop\UNIVERSITY STUDENT MANAGEMENT SYSTEM"
py -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000/login`. The login page provides separate Administrator, Student, and Lecturer login options.

## Initial administrator

If no administrator exists, database seeding creates:

- Username: `admin`
- Password: `Admin@123`

Change this password after first login. Set a random `SECRET_KEY` environment variable before deploying beyond a local classroom demonstration.

## Role accounts

Administrators create student and lecturer accounts from the relevant registration forms by selecting **Create login account**, then providing a unique username and an initial password of at least 10 characters. The application stores password hashes and links each login to its existing person record. Administrators can enable or disable accounts under **Login accounts** without deleting academic history.

Students can view only their own profile, enrolments, and results, print their academic report, and change their password. Lecturers see only courses assigned to them, can review enrolled students and record/update marks while the semester is active, and can print course reports. All roles use the **Password** link to change their own password.

The additive `user_accounts` schema migration preserves the existing `administrators`, students, lecturers, courses, enrolments, and results tables. Existing administrator credentials are linked to an administrator-role account on application startup.

## Tests

```powershell
python -m pytest -q
```
