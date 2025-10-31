import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key")
    # Use app-scoped variable to avoid picking up system-wide DATABASE_URL (e.g., MySQL)
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "APP_DATABASE_URL",
        f"sqlite:///{os.path.join(BASE_DIR, 'app.db')}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # Execution timeout (seconds) for running user code
    EXECUTION_TIMEOUT_SECONDS = int(os.environ.get("EXECUTION_TIMEOUT_SECONDS", "3"))
