class Database:
    def __init__(self, path: str | Path | None = None) -> None:
        if path is None:
            path = resolve_db_path()
        self.path = str(path)
        self._ensure_schema()

    # ... restante idêntico ...