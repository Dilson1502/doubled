"""Create the tables of the rooms in play and of the finished matches."""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

_SCHEMAS = ("live", "game")

# Put each table after the ones it references. The schema `live` holds personal
# data that expires. The schema `game` is kept, so it must never hold names,
# texts or identifiers of the schema `live`.
_TABLES = (
    r"""
    CREATE TABLE live.guests (
        id uuid PRIMARY KEY,
        cookie_hash bytea NOT NULL UNIQUE,
        language text NOT NULL CHECK (language IN ('es', 'en')),
        expires_at timestamptz NOT NULL
    )
    """,
    r"""
    CREATE TABLE live.rooms (
        id uuid PRIMARY KEY,
        code text UNIQUE,
        invite_hash bytea NOT NULL UNIQUE,
        mode text NOT NULL CHECK (mode IN ('group', 'solo')),
        lives smallint NOT NULL CHECK (lives BETWEEN 1 AND 3),
        ais smallint NOT NULL CHECK (ais BETWEEN 0 AND 2),
        status text NOT NULL DEFAULT 'waiting'
            CHECK (status IN ('waiting', 'playing', 'closed')),
        owner uuid,
        epoch bigint NOT NULL DEFAULT 0,
        lease_until timestamptz,
        state jsonb,
        created_at timestamptz NOT NULL DEFAULT now(),
        expires_at timestamptz NOT NULL,
        CHECK (code IS NULL OR status = 'waiting'),
        CHECK ((owner IS NULL) = (lease_until IS NULL))
    )
    """,
    r"""
    CREATE TABLE live.seats (
        id uuid PRIMARY KEY,
        room_id uuid NOT NULL REFERENCES live.rooms ON DELETE CASCADE,
        guest_id uuid NOT NULL UNIQUE REFERENCES live.guests ON DELETE CASCADE,
        name text NOT NULL,
        color text NOT NULL,
        is_host boolean NOT NULL,
        joined_at timestamptz NOT NULL DEFAULT now(),
        UNIQUE (room_id, name),
        UNIQUE (room_id, color)
    )
    """,
    r"""
    CREATE TABLE live.interviews (
        seat_id uuid PRIMARY KEY REFERENCES live.seats ON DELETE CASCADE,
        answers jsonb NOT NULL,
        accepted_at timestamptz NOT NULL DEFAULT now()
    )
    """,
    r"""
    CREATE TABLE live.llm_reservations (
        room_id uuid PRIMARY KEY REFERENCES live.rooms ON DELETE CASCADE,
        calls integer NOT NULL CHECK (calls >= 0),
        ais smallint NOT NULL CHECK (ais BETWEEN 1 AND 2),
        expires_at timestamptz NOT NULL
    )
    """,
    r"""
    CREATE TABLE game.llm_calls (
        id uuid PRIMARY KEY,
        sent_at timestamptz NOT NULL DEFAULT now(),
        model text NOT NULL,
        priority smallint NOT NULL CHECK (priority BETWEEN 1 AND 4),
        outcome text CHECK (outcome IN ('answered', 'discarded', 'limited',
            'timed_out', 'refused', 'invalid')),
        duration_ms integer,
        input_tokens integer,
        output_tokens integer
    )
    """,
    r"""
    CREATE TABLE game.matches (
        id uuid PRIMARY KEY,
        mode text NOT NULL CHECK (mode IN ('group', 'solo')),
        players smallint NOT NULL CHECK (players > 0),
        lives smallint NOT NULL,
        ais smallint NOT NULL,
        rounds smallint NOT NULL,
        impostor_expelled boolean,
        ais_expelled smallint NOT NULL CHECK (ais_expelled BETWEEN 0 AND ais),
        duration_s integer NOT NULL,
        llm_model text,
        llm_calls integer NOT NULL,
        llm_input_tokens bigint NOT NULL,
        llm_output_tokens bigint NOT NULL,
        ended_at timestamptz NOT NULL DEFAULT now()
    )
    """,
    r"""
    CREATE TABLE game.ai_guesses (
        match_id uuid REFERENCES game.matches ON DELETE CASCADE,
        round smallint CHECK (round > 0),
        votes smallint NOT NULL,
        right_votes smallint NOT NULL CHECK (right_votes BETWEEN 0 AND votes),
        PRIMARY KEY (match_id, round)
    )
    """,
)
# Make fast the deletion of what expired and the count of calls per day.
_INDEXES = (
    "CREATE INDEX rooms_expiry ON live.rooms (expires_at)",
    "CREATE INDEX llm_calls_time ON game.llm_calls (sent_at)",
    "CREATE INDEX guests_expiry ON live.guests (expires_at)",
)


def upgrade() -> None:
    """Create both schemas with their tables."""
    for schema in _SCHEMAS:
        op.execute(f"CREATE SCHEMA {schema}")
    for statement in _TABLES + _INDEXES:
        op.execute(statement)


def downgrade() -> None:
    """Drop both schemas with their data."""
    for schema in reversed(_SCHEMAS):
        op.execute(f"DROP SCHEMA {schema} CASCADE")
