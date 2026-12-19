from flask import request
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.notifications import notification_bp

from app.notifications.services import (
    get_user_notifications,
    get_unread_notifications,
    mark_notification_as_read,
    delete_notification
)

from app.utils.api_response import (
    success_response,
    error_response
)


def serialize_notification(notification):

    return {
        "notification_id": notification.id,
        "user_id": notification.user_id,
        "title": notification.title,
        "message": notification.message,
        "notification_type": notification.notification_type,
        "is_read": notification.is_read,
        "related_type": notification.related_type,
        "related_id": notification.related_id,
        "created_at": notification.created_at.isoformat()
    }


# Get all notifications
@notification_bp.route("/", methods=["GET"])
@jwt_required()
def get_notifications():

    current_user = get_jwt_identity()

    notifications = get_user_notifications(
        current_user
    )

    data = [
        serialize_notification(notification)
        for notification in notifications
    ]

    return success_response(
        data=data,
        message="Notifications retrieved successfully",
        status_code=200
    )


# Get unread notifications
@notification_bp.route("/unread", methods=["GET"])
@jwt_required()
def get_unread_notifications_route():

    current_user = get_jwt_identity()

    notifications = get_unread_notifications(
        current_user
    )

    data = [
        serialize_notification(notification)
        for notification in notifications
    ]

    return success_response(
        data=data,
        message="Unread notifications retrieved successfully",
        status_code=200
    )


# Mark notification as read
@notification_bp.route(
    "/<int:notification_id>/read",
    methods=["PUT"]
)
@jwt_required()
def mark_notification_as_read_route(notification_id):

    current_user = get_jwt_identity()

    notification, error = mark_notification_as_read(
        notification_id=notification_id,
        user_id=current_user
    )

    if error:
        return error_response(
            error,
            status_code=404
        )

    return success_response(
        data={
            "notification_id": notification.id,
            "is_read": notification.is_read
        },
        message="Notification marked as read successfully",
        status_code=200
    )


# Delete notification
@notification_bp.route(
    "/<int:notification_id>",
    methods=["DELETE"]
)
@jwt_required()
def delete_notification_route(notification_id):

    current_user = get_jwt_identity()

    notification, error = delete_notification(
        notification_id=notification_id,
        user_id=current_user
    )

    if error:
        return error_response(
            error,
            status_code=404
        )

    return success_response(
        data={
            "notification_id": notification_id
        },
        message="Notification deleted successfully",
        status_code=200
    )