"""Before apply_split.py: point mentions of the split tickets at the correct half (b = second half)."""
import glob, sys
C = sys.argv[1] + '/'
def e(g, *prs):
    p, = glob.glob(C + g); s = open(p).read()
    for a, b in prs:
        assert s.count(a) == 1, (p, s.count(a), a)
        s = s.replace(a, b)
    open(p, 'w').write(s)
T = 'epic/E{}*/tickets/E{}-T{}-*.md'
t = lambda k: T.format(k[1], k[1], k.split('T')[1])
A, F, R = '(E7-T13)', '"E7-T13"', '(E7-T20)'
e('arch/deep-dive/14-*', ('`backend-gate` | E2-T2, E3-T2', '`backend-gate` | E2-T2, E2-T2b, E3-T2'), ('; E7-T20; prod use E8-T18)', '; E7-T20, E7-T20b; prod use E8-T18)'))
e('arch/deep-dive/16-*', ('previous zip | E3-T1, E7-T13 |', 'previous zip | E3-T1, E7-T13, E7-T20b |'), ('| E8-T18, E7-T20, E7-T21,', '| E8-T18, E7-T13b, E7-T20, E7-T20b, E7-T21,'),
  ('git revert | E7-T13, E7-T14, E7-T16 |', 'git revert | E7-T13, E7-T13b, E7-T14, E7-T16 |'), ('git revert | E7-T5, E7-T13, E8-T14 |', 'git revert | E7-T5, E7-T13, E7-T13b, E8-T14 |'))
e('epic/E2*/epic.md', ('gate `backend-gate` | E2-T2 (E3-T2', 'gate `backend-gate` | E2-T2, E2-T2b (E3-T2'), ('the coverage limits hold (E2-T2).', 'the coverage limits hold (E2-T2b).'))
e(t('E3-T1'), ('"E2-T2"]', '"E2-T2", "E2-T2b"]'), ('(same pin as E2-T2;', '(same pin as E2-T2b;'))
e('epic/E7*/epic.md', (', `tests/load` tests; gate', '; gate'), ('| E7-T13 (E7-T20 moves it onto `_deploy`) |\n| `deploy-frontend', '| E7-T13b (E7-T20 moves it onto `_deploy`) |\n| `deploy-frontend'),
  ('| E7-T13 (E7-T20 moves', '| E7-T13b (E7-T20b moves'), ('no gate report needed | E7-T13 |', 'no gate report needed | E7-T13b |'), ('| E7-T13 (first version)', '| E7-T13b (first version)'),
  ('in prod only | E7-T20 |', 'in prod only | E7-T20, E7-T20b |'), ('launch drill; no gate | E7-T20 |', 'launch drill; no gate | E7-T20, E7-T20b |'), ('workflow tests (E7-T13;', 'workflow tests (E7-T13b;'), ('deploy test (E7-T20;', 'deploy test (E7-T20, E7-T20b;'))
e(t('E7-T12'), ('the upload sets it, E7-T13)', 'the upload sets it, E7-T13b)'), ('(E3, E7-T13)', '(E3, E7-T13, E7-T13b)'))
e(t('E7-T14'), (F, '"E7-T13", "E7-T13b"'), ('`write-manifest` (E7-T13)', '`write-manifest` (E7-T13b)'), ('the `env-up` workflows and the base `jobs seed` (E7-T13)', '`env-up` (E7-T13b) and the base `jobs seed` (E7-T13)'), ('rollback (E7-T20)', 'rollback (E7-T20, E7-T20b)'))
e(t('E7-T15'), ('40-migrate-seed.yml', '_migrate-seed.yml'))
e(t('E7-T16'), (F, '"E7-T13", "E7-T13b"'), ('Add to `env-up.yml` (E7-T13)', 'Add to `env-up.yml` (E7-T13b)'))
e(t('E7-T18'), (F, '"E7-T13b"'), ('`deploy-backend.yml` (E7-T13)', '`deploy-backend.yml` (E7-T13b)'), ('env-report.json` (E7-T13)', 'env-report.json` (E7-T13b)'), ('`env-up` (E7-T13)', '`env-up` (E7-T13b)'))
e(t('E7-T21'), (F, '"E7-T13b"'), ('"E7-T20"', '"E7-T20", "E7-T20b"'), ('E7-T13 ships `_smoke.yml` and E7-T20 ships', 'E7-T13b ships `_smoke.yml` and E7-T20 and E7-T20b ship'), ('(first version: E7-T13;', '(first version: E7-T13b;'),
  ('job is green (E7-T13, E7-T14)', 'job is green (E7-T13b, E7-T14)'), ('five points of 17.11, E7-T20)', 'five points of 17.11, E7-T20b)'), ('runbook text (E7-T20)', 'runbook text (E7-T20, E7-T20b)'))
e(t('E8-T18'), ('"E7-T21"', '"E7-T20b", "E7-T21"'), ('E7-T20 builds the SPA step', 'E7-T20b builds the SPA step'), ('(ADR-078, E7-T20)', '(ADR-078, E7-T20, E7-T20b)'), ('go through `_deploy` (E7-T20)', 'go through `_deploy` (E7-T20, E7-T20b)'))
e(t('E9-T1'), ('"E2-T16"', '"E2-T2b", "E2-T16"'))
e(t('E9-T2'), (F, '"E7-T13", "E7-T13b"'), ('`env-up.yml` (E7-T13)', '`env-up.yml` (E7-T13b)'))
e(t('E9-T3'), ('`env-up.yml` (E7-T13)', '`env-up.yml` (E7-T13b)'))
e(t('E9-T5'), ('"E7-T20"', '"E7-T20", "E7-T20b"'), ('rollback.md` (E7-T20)', 'rollback.md` (E7-T20, E7-T20b)'))
e(t('E9-T11'), ('`deploy-demo.yml` (E7-T20)', '`deploy-demo.yml` (E7-T20, E7-T20b)'), ('rollback.md` (E7-T20)', 'rollback.md` (E7-T20, E7-T20b)'))
e('epic/plan.md', ('E7-T19, E7-T20, E7-T21 |', 'E7-T19, E7-T20, E7-T20b, E7-T21 |'), ('E2-T1, E2-T2 and E2-T9 have no dependency', 'E2-T1, E2-T2 and E2-T9 have no dependency (E2-T2b needs E2-T2)'), ('COV["E2-T2 backend CI split"]', 'COV["E2-T2, E2-T2b CI split and coverage gate"]'))
