import os
from pydantic import BaseModel

class Settings(BaseModel):
    PROJECT_NAME: str = "Test Suite That Survives Refactoring"
    VERSION: str = "1.0.0"
    API_PREFIX: str = "/api"
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    SERVICE_LAYER_MIN_COVERAGE: float = 70.0
    TARGET_COVERAGE: float = 85.0

settings = Settings()
