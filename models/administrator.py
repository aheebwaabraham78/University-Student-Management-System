from models.person import Person

class Administrator(Person):
    def __init__(self, username, first_name, last_name, email, telephone=""):
        super().__init__(first_name, last_name, email, telephone)
        self.username = username

    def display_details(self):
        return f"Administrator {self.username}: {self.full_name}"
