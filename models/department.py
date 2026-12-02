class Department:
    def __init__(self, name, code, description=""):
        name=(name or "").strip()
        code=(code or "").strip().upper()
        if not name or not code:
            raise ValueError("Department name and code are required.")
        self.name=name
        self.code=code
        self.description=description.strip()
