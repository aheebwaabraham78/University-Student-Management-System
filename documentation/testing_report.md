# Testing Report

Tests are in `tests/` and use a separate `test_university.db`, initialized and seeded for each test.

## Executed command

```powershell
python -m pytest -q
```

The suite covers the model, authentication, three-role redirects and access restrictions, account creation and password changes, student data isolation, lecturer course assignment boundaries, existing administrator routes, database persistence, CRUD operations, duplicate prevention, closed semesters, marks, grades, and invalid enrolments.

## Latest actual result

Final role-extension run: **45 tests passed** in **48.12 seconds**.
