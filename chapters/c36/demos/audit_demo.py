"""Write an agent's actions to the audit trail, then try to rewrite history."""

import psycopg

from services.atlas_ai.audit import append, verify

DSN = "postgresql://postgres:postgres@localhost:5432/c36"

with psycopg.connect(DSN, autocommit=True) as conn:
    conn.execute("ALTER TABLE agent_audit DISABLE TRIGGER agent_audit_no_truncate")
    conn.execute("TRUNCATE agent_audit")  # reset the demo table only
    conn.execute("ALTER TABLE agent_audit ENABLE TRIGGER agent_audit_no_truncate")

    rid = "c2d9cf628047"
    append(conn, rid, "user:7", "question", {"text": "Worst PM2.5 day in Dharan?"})
    append(
        conn,
        rid,
        "agent:sql-analyst",
        "tool_call",
        {
            "tool": "run_sql",
            "sql": "SELECT date, pm25_mean FROM daily_city_stats"
            " WHERE city = 'dharan' ORDER BY pm25_mean DESC LIMIT 1",
        },
    )
    append(conn, rid, "agent:sql-analyst", "tool_result", {"rows": 1})
    h = append(conn, rid, "agent:sql-analyst", "answer", {"chars": 182})
    print("head:", h[:16], "|", verify(conn))

    try:
        conn.execute("UPDATE agent_audit SET payload = '{}' WHERE seq = 2")
    except psycopg.errors.RaiseException as exc:
        print("UPDATE refused:", exc.diag.message_primary)

    # A superuser can switch the trigger off. The chain still notices.
    conn.execute("ALTER TABLE agent_audit DISABLE TRIGGER agent_audit_no_changes")
    conn.execute(
        "UPDATE agent_audit SET payload = jsonb_set(payload, '{sql}',"
        " '\"SELECT 1\"') WHERE seq = 2"
    )
    conn.execute("ALTER TABLE agent_audit ENABLE TRIGGER agent_audit_no_changes")
    print("after edit:", verify(conn))
