# Cost Runner

An end-to-end cost tracking system for a garment factory.
It compares what an order should cost with what it is really costing, while there is still time to act.

Software Project Lab II (SE 3105), Institute of Information Technology, University of Dhaka.

**Team:** Nafisa Usrat, Miti Ara Ferdousi

## Run the backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # then fill in SECRET_KEY
python -m app.setup_db        # creates the tables and the first administrator
uvicorn app.main:app --reload
```

Then open http://127.0.0.1:8000/docs.

## Run the frontend

Start the backend first, then use a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://127.0.0.1:5173. Frontend API requests use `/api`; the Vite development
server forwards them to the backend at http://127.0.0.1:8000.

Run `python -m app.setup_db` again after pulling new code. It updates your tables and keeps your data.

## Run the tests

```bash
cd backend
python -m pytest
```

## Folders

```
backend/app/
  main.py      starts the app
  routes/      the API URLs
  schemas/     what each API receives and sends back
  services/    formulas and business rules
  models/      the database tables
backend/migrations/ the history of table changes
backend/tests/ automatic checks
docs/          database tables, made from the code
```

## Database

The tables are listed in [docs/database.md](docs/database.md), which is made from the code.

After changing a table in `app/models`, run these inside `backend`:

```bash
alembic revision --autogenerate -m "what changed"   # writes the migration, read it before using it
alembic upgrade head                                # changes your database
python -m app.show_tables                           # updates docs/database.md
```

Commit the model, the migration and `docs/database.md` together. Never edit a migration that is already pushed.
