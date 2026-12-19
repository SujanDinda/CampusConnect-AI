from app.extensions import db
from app.models.contract import Contract
from app.models.milestone import Milestone

from app.notifications.services import create_notification


def create_milestone(
    contract_id,
    client_id,
    title,
    description,
    amount,
    due_date
):
    contract = Contract.query.get(contract_id)

    if not contract:
        return None, "Contract not found"

    if contract.client_id != int(client_id):
        return None, "Permission denied"

    if contract.status == "Cancelled":
        return None, "Cannot create milestone for a cancelled contract"

    existing_milestones = Milestone.query.filter_by(
        contract_id=contract_id
    ).all()

    total_milestone_amount = sum(
        float(milestone.amount)
        for milestone in existing_milestones
    )

    if (
        total_milestone_amount + float(amount)
        > float(contract.agreed_amount)
    ):
        return None, (
            "Total milestone amount cannot "
            "exceed contract agreed amount"
        )

    try:
        milestone = Milestone(
            contract_id=contract_id,
            title=title,
            description=description,
            amount=amount,
            due_date=due_date,
            status="Pending"
        )

        db.session.add(milestone)
        db.session.flush()

        create_notification(
            user_id=contract.freelancer_id,
            title="New Milestone Created",
            message=(
                f"A new milestone '{milestone.title}' "
                f"has been created for your contract."
            ),
            notification_type="milestone_created",
            related_type="milestone",
            related_id=milestone.id
        )

        db.session.commit()

        return milestone, None

    except Exception:
        db.session.rollback()
        raise


def get_milestone(milestone_id, user_id):
    milestone = Milestone.query.get(milestone_id)

    if not milestone:
        return None, "Milestone not found"

    contract = milestone.contract

    if (
        contract.client_id != int(user_id)
        and contract.freelancer_id != int(user_id)
    ):
        return None, "Permission denied"

    return milestone, None


def update_milestone_status(
    milestone_id,
    user_id,
    status
):
    milestone = Milestone.query.get(milestone_id)

    if not milestone:
        return None, "Milestone not found"

    contract = milestone.contract

    if contract.status == "Cancelled":
        return None, (
            "Cannot update milestone status "
            "for a cancelled contract"
        )

    current_status = milestone.status

    # Client workflow
    if contract.client_id == int(user_id):

        allowed_transitions = {
            "Pending": ["In Progress"],
            "Submitted": ["Approved", "Rejected"],
            "Approved": ["Completed"],
            "Rejected": ["In Progress"]
        }

        allowed_statuses = allowed_transitions.get(
            current_status,
            []
        )

        if status not in allowed_statuses:
            return None, (
                f"Cannot change milestone status "
                f"from {current_status} to {status}"
            )

        notification_user_id = contract.freelancer_id

    # Freelancer workflow
    elif contract.freelancer_id == int(user_id):

        if current_status != "In Progress":
            return None, (
                "Freelancer can submit only "
                "an In Progress milestone"
            )

        if status != "Submitted":
            return None, (
                "Freelancer can only change "
                "In Progress to Submitted"
            )

        notification_user_id = contract.client_id

    else:
        return None, "Permission denied"

    try:
        milestone.status = status

        create_notification(
            user_id=notification_user_id,
            title="Milestone Status Updated",
            message=(
                f"Milestone '{milestone.title}' "
                f"status has been updated from "
                f"{current_status} to {status}."
            ),
            notification_type="milestone_status",
            related_type="milestone",
            related_id=milestone.id
        )

        db.session.commit()

        return milestone, None

    except Exception:
        db.session.rollback()
        raise



def get_contract_milestones(
    contract_id,
    user_id
):
    contract = Contract.query.get(
        contract_id
    )

    if not contract:
        return None, "Contract not found"

    # Only the client or freelancer
    # belonging to this contract can view milestones
    if (
        contract.client_id != int(user_id)
        and contract.freelancer_id != int(user_id)
    ):
        return None, "Permission denied"

    milestones = Milestone.query.filter_by(
        contract_id=contract_id
    ).order_by(
        Milestone.id.asc()
    ).all()

    return milestones, None



def delete_milestone(
    milestone_id,
    user_id
):
    milestone = Milestone.query.get(
        milestone_id
    )

    if not milestone:
        return None, "Milestone not found"

    contract = milestone.contract

    # Only the client who owns the contract
    # can delete a milestone
    if contract.client_id != int(user_id):
        return None, "Permission denied"

    # Completed milestones cannot be deleted
    if milestone.status == "Completed":
        return None, (
            "Completed milestone cannot be deleted"
        )

    db.session.delete(milestone)
    db.session.commit()

    return milestone, None