pkill -f "uvicorn prtriage.mcp_app"; sleep 1
PGPASSWORD=postgres psql -q -h localhost -U postgres c52 -c "truncate triage_audit; truncate checkpoints, checkpoint_blobs, checkpoint_writes; drop table if exists triage_runs;" 2>/dev/null
(TRIAGE_FAKE_GITHUB=1 PYTHONPATH=src nohup uvicorn prtriage.mcp_app:app --port 8052 > /tmp/mcp.log 2>&1 &) ; sleep 4
