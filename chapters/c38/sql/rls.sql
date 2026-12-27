-- 1. A login role for the AI service: not the table owner, cannot bypass RLS
DO $$ BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'atlas_app') THEN
    CREATE ROLE atlas_app LOGIN PASSWORD 'app' NOSUPERUSER NOBYPASSRLS;
  END IF;
END $$;
GRANT USAGE ON SCHEMA public TO atlas_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON chunks TO atlas_app;
GRANT USAGE ON SEQUENCE chunks_id_seq TO atlas_app;

-- 2. Turn RLS on; FORCE applies it to the table owner as well
ALTER TABLE chunks ENABLE ROW LEVEL SECURITY;
ALTER TABLE chunks FORCE ROW LEVEL SECURITY;

-- 3. One policy for reads (USING) and writes (WITH CHECK)
DROP POLICY IF EXISTS tenant_isolation ON chunks;
CREATE POLICY tenant_isolation ON chunks
    USING (owner_id = nullif(current_setting('app.owner_id', true), '')::bigint)
    WITH CHECK (owner_id = nullif(current_setting('app.owner_id', true), '')::bigint);
