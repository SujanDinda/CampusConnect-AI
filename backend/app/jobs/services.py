from app.extensions import db

from app.models.job import Job
from app.models.company import Company
from app.models.job_category import JobCategory

from app.models.job_application import JobApplication

from sqlalchemy import or_

from app.notifications.services import create_notification

# ==========================
# Create Job
# ==========================

def create_job(data):

    company = Company.query.get(
        data["company_id"]
    )

    if not company:
        return None, "Company not found"

    category = JobCategory.query.get(
        data["category_id"]
    )

    if not category:
        return None, "Job category not found"

    job = Job(

        company_id=data["company_id"],

        category_id=data["category_id"],

        title=data["title"],

        description=data["description"],

        location=data.get("location"),

        job_type=data["job_type"],

        work_mode=data["work_mode"],

        salary_min=data.get("salary_min"),

        salary_max=data.get("salary_max"),

        experience_required=data.get(
            "experience_required",
            0
        ),

        vacancies=data.get(
            "vacancies",
            1
        ),

        application_deadline=data.get(
            "application_deadline"
        )

    )

    db.session.add(job)
    db.session.commit()

    return job, None


# ==========================
# Create Job Category
# ==========================

def create_job_category(data):

    existing = JobCategory.query.filter_by(
        name=data["name"]
    ).first()

    if existing:
        return None, "Job category already exists"

    category = JobCategory(
        name=data["name"],
        description=data.get("description")
    )

    db.session.add(category)
    db.session.commit()

    return category, None


# ==========================
# Create Company
# ==========================

def create_company(owner_id, data):

    existing = Company.query.filter_by(
        name=data["name"]
    ).first()

    if existing:
        return None, "Company already exists"

    company = Company(

        owner_id=owner_id,

        name=data["name"],

        description=data.get("description"),

        website=data.get("website"),

        logo=data.get("logo"),

        industry=data.get("industry")

    )

    db.session.add(company)
    db.session.commit()

    return company, None


# ==========================
# Get All Jobs
# ==========================

def get_all_jobs(
    search=None,
    location=None,
    job_type=None,
    work_mode=None,
    company_id=None,
    category_id=None,
    salary_min=None,
    salary_max=None,
    page=1,
    per_page=10,
    sort="newest",
):

    query = Job.query.filter_by(
        is_active=True
    )

    if search:

        query = query.filter(

            or_(

                Job.title.ilike(f"%{search}%"),

                Job.description.ilike(f"%{search}%"),

                Job.location.ilike(f"%{search}%")

            )

        )

    if location:

        query = query.filter(
            Job.location.ilike(f"%{location}%")
        )

    if job_type:

        query = query.filter(
            Job.job_type == job_type
        )

    if work_mode:

        query = query.filter(
            Job.work_mode == work_mode
        )

    if company_id:
        query = query.filter(
            Job.company_id == company_id
        )

    if category_id:
        query = query.filter(
            Job.category_id == category_id
        )

    if salary_min is not None:
        query = query.filter(
            Job.salary_min >= salary_min
        )
    if salary_max is not None:
        query = query.filter(
            Job.salary_max <= salary_max
        )

    if sort == "newest":
        query = query.order_by(
            Job.created_at.desc()
        )

    elif sort == "oldest":
        query = query.order_by(
            Job.created_at.asc()
        )

    elif sort == "salary_low":
        query = query.order_by(
            Job.salary_min.asc()
        )

    elif sort == "salary_high":
        query = query.order_by(
            Job.salary_max.desc()
        )

    return query.paginate(
        page = page,
        per_page = per_page,
        error_out = False
    )

# ==========================
# Get Job By ID
# ==========================

def get_job_by_id(job_id):

    job = Job.query.filter_by(
        id=job_id,
        is_active=True
    ).first()

    if not job:
        return None

    return job


# ==========================
# Update Job
# ==========================

def update_job(job_id, data):

    job = Job.query.filter_by(
        id=job_id,
        is_active=True
    ).first()

    if not job:
        return None, "Job not found"

    for key, value in data.items():

        if hasattr(job, key):
            setattr(job, key, value)

    db.session.commit()

    return job, None


# ==========================
# Delete Job (Soft Delete)
# ==========================

def delete_job(job_id):

    job = Job.query.filter_by(
        id=job_id,
        is_active=True
    ).first()

    if not job:
        return False, "Job not found"

    job.is_active = False

    db.session.commit()

    return True, None


# ==========================
# Apply Job
# ==========================

def apply_for_job(applicant_id, data):

    job = Job.query.filter_by(
        id=data["job_id"],
        is_active=True
    ).first()

    if not job:
        return None, "Job not found"

    existing = JobApplication.query.filter_by(
        job_id=data["job_id"],
        applicant_id=applicant_id
    ).first()

    if existing:
        return None, "You have already applied"

    application = JobApplication(
        job_id=data["job_id"],
        applicant_id=applicant_id,
        cover_letter=data.get("cover_letter"),
        resume_url=data.get("resume_url"),
        proposed_amount=data.get("proposed_amount"),
        delivery_days=data.get("delivery_days")
    )

    db.session.add(application)

    try:
        db.session.flush()

        create_notification(
            user_id=job.company.owner_id,
            title="New Job Application",
            message=f"A new application has been submitted for your job: {job.title}",
            notification_type="job_application",
            related_type="application",
            related_id=application.id
        )

        db.session.commit()

    except Exception:
        db.session.rollback()
        raise

    return application, None


# ==========================
# Get My Applications
# ==========================

def get_my_applications(applicant_id):

    return (
        JobApplication.query
        .filter_by(applicant_id=applicant_id)
        .all()
    )


# ==========================
# Get Applicants for a Job
# ==========================

def get_job_applications(job_id):

    return (
        JobApplication.query
        .filter_by(job_id=job_id)
        .all()
    )


# ==========================
# Update Application Status
# ==========================

def update_application_status(
    application_id,
    status
):
    application = JobApplication.query.get(
        application_id
    )

    if not application:
        return None, "Application not found"

    previous_status = application.status

    if previous_status == status:
        return application, None

    try:
        application.status = status

        create_notification(
            user_id=application.applicant_id,
            title="Application Status Updated",
            message=(
                f"Your application for "
                f"{application.job.title} "
                f"has been updated to {status}."
            ),
            notification_type="application_status",
            related_type="application",
            related_id=application.id
        )

        db.session.commit()

        return application, None

    except Exception:
        db.session.rollback()
        raise


# ==========================
# Withdraw Application
# ==========================

def withdraw_application(
    application_id,
    applicant_id
):

    application = JobApplication.query.filter_by(
        id=application_id,
        applicant_id=applicant_id
    ).first()

    if not application:
        return False, "Application not found"

    db.session.delete(application)
    db.session.commit()

    return True, None