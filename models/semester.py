class Semester:
    def __init__(self, name, academic_year, start_date, end_date, status="Closed"):
        if not all((name,academic_year,start_date,end_date)):
            raise ValueError("All semester fields are required.")
        if end_date<start_date:
            raise ValueError("End date cannot be before start date.")
        if status not in ("Active","Closed"):
            raise ValueError("Semester status must be Active or Closed.")
        self.name=name.strip()
        self.academic_year=academic_year.strip()
        self.start_date=start_date
        self.end_date=end_date
        self.status=status
