"""Create a tiny users/documents schema in the c37 database."""

import psycopg

DSN = "postgresql://postgres:postgres@localhost:5432/c37"

with psycopg.connect(DSN) as conn:
    conn.execute("DROP TABLE IF EXISTS documents, users")
    conn.execute(
        """
        CREATE TABLE users (
            id serial PRIMARY KEY, username text UNIQUE, password_hash text
        );
        CREATE TABLE documents (
            id serial PRIMARY KEY, owner_id int REFERENCES users, title text
        );
        INSERT INTO users (username, password_hash) VALUES
            ('asha', 'pbkdf2_sha256$1000000$Xq...'),
            ('chandra', 'argon2$argon2id$v=19$m=102400...');
        INSERT INTO documents (owner_id, title) VALUES
            (1, 'Q3 sensor budget'), (1, 'Pokhara field notes'),
            (2, 'Board deck (confidential)');
        """
    )
print("ready")
