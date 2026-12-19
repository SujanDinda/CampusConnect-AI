from flask import Blueprint

notification_bp = Blueprint(
    "notifications",
    __name__,
    url_prefix="/api/v1/notifications"
)