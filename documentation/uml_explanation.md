# UML and Object-Oriented Design

## Relationships

- `Person` is an abstract base class inherited by `Student`, `Lecturer`, and `Administrator`. Shared names and email information are in `Person`; specialized role details are in subclasses.
- `Department` aggregates programmes, students, lecturers, and courses. This association means a department remains meaningful without its members.
- A `Programme` is associated with one department and can contain many students.
- `Enrolment` associates exactly one student, one course, and one semester.
- `Result` belongs to at most one enrolment and enforces a one-result-per-enrolment database unique constraint.
- `UserAccount` has a unique username and email, a password hash, an active flag, and one role-specific foreign key. Its role-specific link is optional for each person until an administrator provisions a login.
- Manager classes coordinate database operations and receive a `DatabaseManager` dependency.

## Multiplicity

- `Department "1" -- "0..*" Programme`: every programme has one department; a department may have no programmes initially.
- `Student "1" -- "0..*" Enrolment`: a student may have no enrolments or many enrolments.
- `Enrolment "1" -- "0..1" Result`: an enrolment may have no result until marks are entered or exactly one result.
