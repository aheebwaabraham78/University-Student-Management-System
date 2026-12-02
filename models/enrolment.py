class Enrolment:
    def __init__(self, student_id, course_id, semester_id):
        if not all((student_id, course_id, semester_id)):
            raise ValueError("A valid student, course and semester are required.")
        self.student_id = student_id
        self.course_id = course_id
        self.semester_id = semester_id
