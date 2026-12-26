"""Writes the audit trail."""

from sqlalchemy.orm import Session

from app.models.user import AuditLog


def record(db: Session, user_id: int | None, action: str, row, old: dict | None, new: dict | None):
    """Add one audit row. It is saved together with the change itself."""
    db.add(
        AuditLog(
            user_id=user_id,
            action=action,
            table_name=row.__tablename__,
            record_id=row.id,
            old_value=old,
            new_value=new,
        )
    )
