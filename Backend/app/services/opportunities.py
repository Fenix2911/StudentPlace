from sqlmodel import col, or_, select

from app.models import Opportunity, OpportunityStatus, Startup, utc_now


def open_opportunities():
    """Query for opportunities students can apply to right now.

    Mirrors `Opportunity.accepts_applications`. Joins Startup, so callers can filter
    on it.
    """
    return (
        select(Opportunity)
        .join(Startup)
        .where(
            Startup.is_active,
            Opportunity.status == OpportunityStatus.open,
            or_(
                col(Opportunity.deadline).is_(None),
                col(Opportunity.deadline) >= utc_now().date(),
            ),
        )
    )
