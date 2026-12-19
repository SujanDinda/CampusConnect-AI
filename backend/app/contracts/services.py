from app.extensions import db
from app.models.job_application import JobApplication
from app.models.contract import Contract

from app.notifications.services import create_notification


def create_contract(application_id, client_id):
    application = JobApplication.query.get(application_id)

    if not application:
        return None, "Application not found"

    if application.status != "Accepted":
        return None, "Only accepted applications can create a contract"

    if application.job.company.owner_id != int(client_id):
        return None, "Permission denied"

    existing_contract = Contract.query.filter_by(
        application_id=application_id
    ).first()

    if existing_contract:
        return None, "Contract already exists for this application"

    try:
        contract = Contract(
            job_id=application.job_id,
            application_id=application.id,
            client_id=client_id,
            freelancer_id=application.applicant_id,
            agreed_amount=application.proposed_amount,
            status="Active"
        )

        db.session.add(contract)
        db.session.flush()

        # Notify Client
        create_notification(
            user_id=client_id,
            title="Contract Created Successfully",
            message=(
                f"Your contract for {application.job.title} "
                f"has been created successfully."
            ),
            notification_type="contract_created",
            related_type="contract",
            related_id=contract.id
        )

        # Notify Freelancer
        create_notification(
            user_id=application.applicant_id,
            title="New Contract Created",
            message=(
                f"A contract has been created for your accepted application "
                f"for {application.job.title}."
            ),
            notification_type="contract_created",
            related_type="contract",
            related_id=contract.id
        )

        db.session.commit()

        return contract, None

    except Exception:
        db.session.rollback()
        raise

def get_contract(contract_id):
    contract = Contract.query.get(contract_id)

    if not contract:
        return None, "Contract not found"

    return contract, None


def update_contract_status(contract_id, client_id, status):
    contract = Contract.query.get(contract_id)

    if not contract:
        return None, "Contract not found"

    # Only the client who owns the contract can update its status
    if contract.client_id != int(client_id):
        return None, "Permission denied"

    previous_status = contract.status

    contract.status = status

    # Notify freelancer only when status actually changes
    if previous_status != status:
        try:
            create_notification(
                user_id=contract.freelancer_id,
                title="Contract Status Updated",
                message=(
                    f"Your contract for {contract.job.title} "
                    f"has been updated from {previous_status} "
                    f"to {status}."
                ),
                notification_type="contract_status",
                related_type="contract",
                related_id=contract.id
            )

            db.session.commit()

        except Exception:
            db.session.rollback()
            raise

    return contract, None

def update_contract_dates(
    contract_id,
    client_id,
    start_date,
    end_date
):
    contract = Contract.query.get(contract_id)

    if not contract:
        return None, "Contract not found"

    # Only the client who owns the contract can update dates
    if contract.client_id != int(client_id):
        return None, "Permission denied"

    contract.start_date = start_date
    contract.end_date = end_date

    db.session.commit()

    return contract, None