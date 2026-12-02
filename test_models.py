import pytest
from models.student import Student
from models.lecturer import Lecturer
from models.administrator import Administrator
from models.person import Person
from models.result import Result

def test_create_student():
    s=Student("U0001","Alice","Akello","Female","alice@example.com",year_of_study=1)
    assert s.registration_number=="U0001"

def test_empty_student_name_rejected():
    with pytest.raises(ValueError): Student("U0001","","Akello","Female","alice@example.com")

def test_inheritance():
    s=Student("U0001","Alice","Akello","Female","alice@example.com")
    l=Lecturer("L001","John","Doe","john@example.com")
    a=Administrator("admin","System","Admin","admin@example.com")
    assert isinstance(s,Person) and isinstance(l,Person) and isinstance(a,Person)

def test_polymorphism():
    people=[Student("U0001","Alice","Akello","Female","a@example.com"),
            Lecturer("L001","John","Doe","j@example.com"),
            Administrator("admin","System","Admin","admin@example.com")]
    details=[p.display_details() for p in people]
    assert details[0].startswith("Student") and details[1].startswith("Lecturer") and details[2].startswith("Administrator")

def test_encapsulation_rejects_empty_name():
    s=Student("U0001","Alice","Akello","Female","a@example.com")
    with pytest.raises(ValueError): s.first_name=""

def test_negative_marks_rejected():
    with pytest.raises(ValueError): Result(1,-1)

def test_marks_above_100_rejected():
    with pytest.raises(ValueError): Result(1,101)

@pytest.mark.parametrize("marks,grade",[(80,"A"),(70,"B+"),(65,"B"),(60,"C+"),(55,"C"),(50,"D+"),(45,"D"),(40,"E"),(39,"F")])
def test_grade_calculation(marks,grade):
    assert Result(1,marks).grade==grade
