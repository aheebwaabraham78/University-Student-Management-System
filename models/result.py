GRADING_SCALE = (
    (80, "A", "Excellent"),
    (70, "B+", "Very Good"),
    (65, "B", "Good"),
    (60, "C+", "Fairly Good"),
    (55, "C", "Fair"),
    (50, "D+", "Pass"),
    (45, "D", "Marginal Pass"),
    (40, "E", "Conditional Pass"),
)

class Result:
    def __init__(self, enrolment_id, marks):
        self.enrolment_id = enrolment_id
        self.marks = marks

    @property
    def marks(self):
        return self._marks

    @marks.setter
    def marks(self, value):
        marks = float(value)
        if marks < 0 or marks > 100:
            raise ValueError("Marks must be between 0 and 100.")
        self._marks = marks

    @property
    def grade(self):
        for minimum, letter, description in GRADING_SCALE:
            if self.marks >= minimum:
                return letter
        return "F"

    def grade_point(self):
        return {"A": 5.0, "B+": 4.5, "B": 4.0, "C+": 3.5, "C": 3.0,
                "D+": 2.5, "D": 2.0, "E": 1.5, "F": 0.0}.get(self.grade, 0.0)
