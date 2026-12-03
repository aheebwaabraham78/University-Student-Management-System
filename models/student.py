from models.person import Person

class Student(Person):
    def __init__(self, registration_number, first_name, last_name, gender, email,
                 telephone="", date_of_birth="", department_id=None,
                 programme_id=None, year_of_study=1, status="Active"):
        super().__init__(first_name, last_name, email, telephone)
        self.registration_number = registration_number
        self.gender = gender
        self.date_of_birth = date_of_birth
        self.department_id = department_id
        self.programme_id = programme_id
        self.year_of_study = year_of_study
        self.status = status

    @property
    def registration_number(self):
        return self._registration_number

    @registration_number.setter
    def registration_number(self, value):
        value = (value or "").strip().upper()
        if not value:
            raise ValueError("Registration number is required.")
        self._registration_number = value

    @property
    def year_of_study(self):
        return self._year_of_study

    @year_of_study.setter
    def year_of_study(self, value):
        value = int(value)
        if value < 1 or value > 6:
            raise ValueError("Year of study must be between 1 and 6.")
        self._year_of_study = value

    def display_details(self):
        return f"Student {self.registration_number}: {self.full_name}"
