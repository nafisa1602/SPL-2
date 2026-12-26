"""Writes docs/database.md from the code, so the SRS always matches it.

Run after changing a table:  python -m app.show_tables
"""

from pathlib import Path

from sqlalchemy.dialects import postgresql

from app import models
from app.database import Base

OUTPUT = Path(__file__).resolve().parents[2] / "docs" / "database.md"
ORDER = [
    models.user, models.order, models.costing, models.purchase,
    models.production, models.export, models.market, models.cost,
]


def describe(column) -> str:
    keys = ["PK"] if column.primary_key else []
    keys += [f"FK → {key.column.table.name}" for key in column.foreign_keys]
    if column.unique:
        keys.append("unique")
    kind = column.type.compile(dialect=postgresql.dialect())
    empty = "yes" if column.nullable else "no"
    return f"| {column.name} | {kind} | {', '.join(keys)} | {empty} |"


def main():
    text = ["# Database tables", "", "Made from the code by `python -m app.show_tables`. Do not edit by hand."]
    for module in ORDER:
        text += ["", f"## {module.__doc__.strip().rstrip('.')}"]
        for item in vars(module).values():
            is_table = hasattr(item, "__table__") and item.__module__ == module.__name__
            if is_table:
                text += ["", f"### {item.__table__.name}", ""]
                text += ["| Column | Type | Key | Can be empty |", "|---|---|---|---|"]
                text += [describe(column) for column in item.__table__.columns]
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text("\n".join(text) + "\n", encoding="utf-8")
    print(f"Wrote {len(Base.metadata.tables)} tables to {OUTPUT}")


if __name__ == "__main__":
    main()
