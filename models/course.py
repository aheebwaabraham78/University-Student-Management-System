class Course:
    def __init__(self, course_code, title, credit_units, department_id=None, programme_id=None, lecturer_id=None):
        if not (course_code or "").strip() or not (title or "").strip():
            raise ValueError("Course code and title are required.")
        if int(credit_units)<1:
            raise ValueError("Credit units must be positive.")
        self.course_code=course_code.strip().upper()
        self.title=title.strip()
        self.credit_units=int(credit_units)
        self.department_id=department_id or None
        self.programme_id=programme_id or None
        self.lecturer_id=lecturer_id or None
