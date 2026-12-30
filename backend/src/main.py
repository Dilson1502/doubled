"""Start the application for the server: uvicorn src.main:app."""

from src.api import application
from src.config import settings

app = application.create_app(settings.read_from_environment())
