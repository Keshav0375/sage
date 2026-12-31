#!/usr/bin/env bash
# Schema-only dump of the probe database without pg_dump's per-run \restrict lines.
perl -e 'alarm 120; exec @ARGV' docker exec t17-pg pg_dump -U postgres --schema-only probe | grep -Ev '^\\(un)?restrict'
