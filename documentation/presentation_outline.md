# Presentation Outline

1. Project title and student context
2. Problem and objectives
3. Milestone 1: UML and class design
4. Milestone 2: abstraction and encapsulation
5. Milestone 3: Person inheritance and reusable data
6. Milestone 4: polymorphic `display_details()` behavior
7. Milestone 5: SQLite integrity and automated testing
8. Live demonstration: login, dashboard, registrations, enrolments, results, and reports
9. Database schema and foreign keys
10. Limitations and conclusion

## Examination defence questions

- Why use an abstract `Person`? It defines a required common interface while preventing direct base-class instantiation.
- How are marks protected? `Result.marks` validates 0 to 100.
- How is duplicate enrolment prevented? A UNIQUE constraint covers student, course, and semester.
- Why are results isolated in a manager? It centralizes validation and database logic instead of placing it in routes.
