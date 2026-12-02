class Programme:
    def __init__(self, department_id, name, code, duration_years):
        if not department_id:
            raise ValueError("A department is required.")
        if not (name or "").strip() or not (code or "").strip():
            raise ValueError("Programme name and code are required.")
        if int(duration_years)<1:
            raise ValueError("Programme duration must be positive.")
        self.department_id=department_id
        self.name=name.strip()
        self.code=code.strip().upper()
        self.duration_years=int(duration_years)
