#!/bin/bash
# upgrade 0009 with rows -> head -> downgrade -> head (database m9b), then RLS flags, policies, grants
cd "$(dirname "$0")"
./run.sh psql postgres -qc "create database m9b"
./run.sh alembic m9b upgrade 0009 >/dev/null 2>&1; echo "upgrade 0009 exit=$?"
./run.sh psql m9b -qc "insert into tenants(id,slug,kind) values (gen_random_uuid(),'x','firm'); insert into llm_ledger(id,provider,model,tokens_in,tokens_out,cost_usd,tenant_id,turn_id,month) select gen_random_uuid(),'openai','m',1,1,0.001,(select id from tenants limit 1),gen_random_uuid(),'2026-12-01' from generate_series(1,1000)"
for c in "upgrade head" "downgrade -1" "upgrade head"; do ./run.sh alembic m9b $c >/dev/null 2>&1; echo "$c exit=$?"
  ./run.sh psql m9b -Atc "select 'rev|ledger rows|new tables|budget column|ledger policies', version_num,(select count(*) from llm_ledger),(select count(*) from pg_tables where tablename in ('tenant_budget','budget_reservation')),(select count(*) from information_schema.columns where table_name='tenants' and column_name='monthly_budget_usd'),(select count(*) from pg_policies where tablename='llm_ledger') from alembic_version"; done
./run.sh psql m9b -c "select relname,relrowsecurity,relforcerowsecurity,pg_get_userbyid(relowner) from pg_class where relname in ('tenant_budget','budget_reservation','llm_ledger','tenants')" -c "select tablename,policyname,permissive,roles,cmd,qual,with_check from pg_policies where tablename in ('tenant_budget','budget_reservation','llm_ledger','tenants') order by 1,2" -c '\dp tenant_budget' -c '\dp budget_reservation' -c '\dp llm_ledger' -c '\dp tenants' -c "set role fa_owner" -c "update tenants set monthly_budget_usd=5"
