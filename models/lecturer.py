from models.person import Person

class Lecturer(Person):
    def __init__(self, staff_number, first_name, last_name, email, telephone="", department_id=None):
        super().__init__(first_name, last_name, email, telephone)
        self.staff_number = staff_number
        self.department_id = department_id

    def display_details(self):
        return f"Lecturer {self.staff_number}: {self.full_name}"
