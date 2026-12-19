from app.extensions import db
from app.models.notification import Notification



def create_notification(
    user_id,
    title,
    message,
    notification_type,
    related_type=None,
    related_id=None
):
    notification = Notification(
        user_id=int(user_id),
        title=title,
        message=message,
        notification_type=notification_type,
        related_type=related_type,
        related_id=related_id,
        is_read=False
    )

    db.session.add(notification)

    return notification


def get_user_notifications(user_id):

    notifications = Notification.query.filter_by(
        user_id=int(user_id)
    ).order_by(
        Notification.created_at.desc()
    ).all()

    return notifications


def get_unread_notifications(user_id):

    notifications = Notification.query.filter_by(
        user_id=int(user_id),
        is_read=False
    ).order_by(
        Notification.created_at.desc()
    ).all()

    return notifications


def mark_notification_as_read(
    notification_id,
    user_id
):

    notification = Notification.query.filter_by(
        id=notification_id,
        user_id=int(user_id)
    ).first()

    if not notification:
        return None, "Notification not found"

    notification.is_read = True

    db.session.commit()

    return notification, None


def delete_notification(
    notification_id,
    user_id
):

    notification = Notification.query.filter_by(
        id=notification_id,
        user_id=int(user_id)
    ).first()

    if not notification:
        return None, "Notification not found"

    db.session.delete(notification)

    db.session.commit()

    return notification, None