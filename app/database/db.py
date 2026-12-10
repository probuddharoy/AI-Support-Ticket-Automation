import sqlite3
from flask import current_app, g

#Call the database if it already exists
def get_db():                               
    if "db" not in g:
        g.db = sqlite3.connect(
            current_app.config["DATABASE"],
            timeout=10
        )
        g.db.row_factory = sqlite3.Row

    return g.db

#Call to close the database once the entry is done
def close_db(exception=None):               
    db = g.pop("db", None)

    if db is not None:
        db.close()

#making the initial database to insert the values in it
#running the create database command for SQLite database
def init_db(app):                           
    app.teardown_appcontext(close_db)

    with app.app_context():
        db = get_db()
        db.execute("PRAGMA journal_mode=WAL")

        db.execute("""
            CREATE TABLE IF NOT EXISTS tickets (
                id TEXT PRIMARY KEY,
                customer_name TEXT NOT NULL,
                complaint TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)                                 
        columns = {
            row["name"]
            for row in db.execute("PRAGMA table_info(tickets)").fetchall()
        }                                   

#adding extra columns , making a new codeblock since doing it in the iniit_db might mess up 
#the older entries since they didnt have those columns 
        new_columns = {
            "category": "TEXT",
            "priority": "TEXT",
            "assigned_team": "TEXT",
            "attempt_count": "INTEGER NOT NULL DEFAULT 0",
            "next_retry_at": "TEXT",
            "last_error": "TEXT",
            "processing_started_at": "TEXT",
            "classification_source": "TEXT"
        }                                   

        for column, datatype in new_columns.items():
            if column not in columns:
                db.execute(
                    f"ALTER TABLE tickets ADD COLUMN {column} {datatype}"
                )

        db.commit()
        db.execute("""
            CREATE INDEX IF NOT EXISTS idx_tickets_retry_lookup
            ON tickets(status, next_retry_at)
        """)                                
