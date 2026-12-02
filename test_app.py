import pytest
import sqlite3

def test_login(client):
    response=client.post("/login",data={"username":"admin","password":"Admin@123"},follow_redirects=True)
    assert response.status_code==200
    assert b"Dashboard" in response.data

def test_protected_page(client):
    response=client.get("/",follow_redirects=True)
    assert b"Administrator Login" in response.data

def test_dashboard_uses_database(client,login):
    response=client.get("/")
    assert response.status_code==200
    assert b"Students" in response.data

def test_create_student(client,login,app):
    response=client.post("/students/new",data={
        "registration_number":"UCU/001","first_name":"Mary","last_name":"Nassuna",
        "gender":"Female","email":"mary@example.com","telephone":"700000001",
        "date_of_birth":"2005-01-10","department_id":"1","programme_id":"1",
        "year_of_study":"1","status":"Active"},follow_redirects=True)
    assert response.status_code==200
    assert b"Mary" in response.data

def test_duplicate_registration_rejected(client,login,app):
    data={"registration_number":"DUP/001","first_name":"Tom","last_name":"Okello","gender":"Male",
          "email":"tom@example.com","department_id":"1","programme_id":"1","year_of_study":"1","status":"Active"}
    assert client.post("/students/new",data=data).status_code==302
    response=client.post("/students/new",data=data)
    assert b"unique value" in response.data

def test_update_student(client,login):
    client.post("/students/new",data={"registration_number":"UPD/001","first_name":"Old","last_name":"Name","gender":"Male","email":"old@example.com","department_id":"1","programme_id":"1","year_of_study":"1","status":"Active"})
    response=client.post("/students/1/edit",data={"registration_number":"UPD/001","first_name":"New","last_name":"Name","gender":"Male","email":"new@example.com","department_id":"1","programme_id":"1","year_of_study":"2","status":"Active"},follow_redirects=True)
    assert b"New" in response.data

def test_create_department_and_programme(client,login):
    response=client.post("/departments",data={"name":"Engineering","code":"ENG","description":"Engineering"},follow_redirects=True)
    assert b"Engineering" in response.data
    response=client.post("/programmes",data={"department_id":"1","name":"Bachelor of Engineering","code":"BENG","duration_years":"4"},follow_redirects=True)
    assert b"Bachelor of Engineering" in response.data

def test_create_course(client,login):
    response=client.post("/courses",data={"course_code":"CSC9999","title":"Software Testing","credit_units":"3","department_id":"1","programme_id":"1","lecturer_id":"1"},follow_redirects=True)
    assert b"Software Testing" in response.data

def test_duplicate_course_rejected(client,login):
    data={"course_code":"CSC8888","title":"One","credit_units":"3","department_id":"1","programme_id":"1"}
    client.post("/courses",data=data)
    response=client.post("/courses",data=data)
    assert b"unique value" in response.data

def test_enrolment_and_duplicate(client,login,app):
    client.post("/students/new",data={"registration_number":"ENR/001","first_name":"Enrol","last_name":"Student","gender":"Male","email":"enrol@example.com","department_id":"1","programme_id":"1","year_of_study":"1","status":"Active"})
    data={"student_id":"1","course_id":"1","semester_id":"1"}
    assert b"enrolled" in client.post("/enrolments",data=data,follow_redirects=True).data
    response=client.post("/enrolments",data=data)
    assert b"unique value" in response.data

def test_closed_semester_rejects_enrolment(client,login,app):
    client.post("/students/new",data={"registration_number":"CLS/001","first_name":"Closed","last_name":"Student","gender":"Female","email":"closed@example.com","department_id":"1","programme_id":"1","year_of_study":"1","status":"Active"})
    from app import db
    with db.connect() as con:
        con.execute("UPDATE semesters SET status='Closed' WHERE id=1")
    response=client.post("/enrolments",data={"student_id":"1","course_id":"1","semester_id":"1"})
    assert b"closed semester" in response.data

def test_record_result_and_grade(client,login):
    client.post("/students/new",data={"registration_number":"RES/001","first_name":"Result","last_name":"Student","gender":"Male","email":"result@example.com","department_id":"1","programme_id":"1","year_of_study":"1","status":"Active"})
    response=client.post("/enrolments",data={"student_id":"1","course_id":"1","semester_id":"1"},follow_redirects=True)
    assert b"enrolled" in response.data
    response=client.post("/results",data={"enrolment_id":"1","marks":"82"},follow_redirects=True)
    assert b"A" in response.data

def test_negative_and_over100_marks_rejected(client,login):
    client.post("/students/new",data={"registration_number":"MRK/001","first_name":"Mark","last_name":"Student","gender":"Male","email":"mark@example.com","department_id":"1","programme_id":"1","year_of_study":"1","status":"Active"})
    client.post("/enrolments",data={"student_id":"1","course_id":"1","semester_id":"1"})
    assert b"between 0 and 100" in client.post("/results",data={"enrolment_id":"1","marks":"-1"}).data
    assert b"between 0 and 100" in client.post("/results",data={"enrolment_id":"1","marks":"101"}).data

def test_invalid_enrolment_result_rejected(client,login):
    response=client.post("/results",data={"enrolment_id":"999","marks":"70"})
    assert b"does not exist" in response.data
