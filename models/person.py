from abc import ABC, abstractmethod
import re

class Person(ABC):
    def __init__(self, first_name, last_name, email, telephone=""):
        self.first_name = first_name
        self.last_name = last_name
        self.email = email
        self.telephone = telephone

    @property
    def first_name(self):
        return self._first_name

    @first_name.setter
    def first_name(self, value):
        value = (value or "").strip()
        if not value:
            raise ValueError("First name is required.")
        self._first_name = value

    @property
    def last_name(self):
        return self._last_name

    @last_name.setter
    def last_name(self, value):
        value = (value or "").strip()
        if not value:
            raise ValueError("Last name is required.")
        self._last_name = value

    @property
    def email(self):
        return self._email

    @email.setter
    def email(self, value):
        value = (value or "").strip()
        if value and not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", value):
            raise ValueError("Enter a valid email address.")
        self._email = value

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    @abstractmethod
    def display_details(self):
        pass
