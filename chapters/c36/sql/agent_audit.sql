CREATE TABLE IF NOT EXISTS agent_audit (
    seq         bigint PRIMARY KEY,           -- 1, 2, 3 ... no gaps
    created_at  timestamptz NOT NULL,
    request_id  text NOT NULL,
    actor       text NOT NULL,                -- "user:7" or "agent:sql-analyst"
    action      text NOT NULL,                -- "tool_call", "tool_result", ...
    payload     jsonb NOT NULL,
    prev_hash   char(64) NOT NULL,
    hash        char(64) NOT NULL UNIQUE
);

-- Append-only: refuse UPDATE and DELETE for everyone, owner included.
CREATE OR REPLACE FUNCTION agent_audit_append_only() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'agent_audit is append-only (% refused)', TG_OP;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE TRIGGER agent_audit_no_changes
    BEFORE UPDATE OR DELETE ON agent_audit
    FOR EACH ROW EXECUTE FUNCTION agent_audit_append_only();

CREATE OR REPLACE TRIGGER agent_audit_no_truncate
    BEFORE TRUNCATE ON agent_audit
    FOR EACH STATEMENT EXECUTE FUNCTION agent_audit_append_only();
