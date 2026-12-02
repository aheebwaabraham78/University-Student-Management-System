# Class Documentation

## Encapsulation

`Person` stores names and email through private backing fields and public properties. Empty names and invalid email formats are rejected. `Student.registration_number` is normalized and empty values are rejected. `Student.year_of_study` and `Result.marks` validate numeric ranges before assignment.

## Abstraction

`Person` is an abstract base class using `abc.ABC`. It declares the public `display_details()` interface and requires each subclass to implement it. Callers can process all people polymorphically without knowing their subclass implementation.

## Inheritance

`Student`, `Lecturer`, and `Administrator` inherit shared state and behavior from `Person` and call `super().__init__()`. Each overrides `display_details()`.

## Inheritance risk

A person role should not be modelled by multiple inheritance when one person can hold several roles. The project avoids this tight coupling by using a single Person-to-specialized-role hierarchy. Shared person data remains reusable, while role-specific fields remain in subclasses.

## Managers and database

`StudentManager`, `EnrolmentManager`, and `ResultsManager` isolate validation and data operations from Flask routes. `DatabaseManager` owns SQLite connections, foreign-key enforcement, schema initialization, and transaction control.
