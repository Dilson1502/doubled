"""Create the web application."""

import fastapi

from src.api import routes
from src.config import settings

_TITLE = "Doubled API"
_VERSION = "0.1.0"


def create_app(app_settings: settings.Settings) -> fastapi.FastAPI:
    """Build the application.

    Args:
        app_settings: Settings of the backend.

    Returns:
        The application.
    """
    app = fastapi.FastAPI(title=_TITLE, version=_VERSION)
    app.state.settings = app_settings
    app.include_router(routes.router)
    return app
