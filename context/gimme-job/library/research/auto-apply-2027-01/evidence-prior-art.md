# EVIDENCE: open-source job auto-apply tools

Step research.1, workflow wf-20270101-1710-cfe9. All stars and dates read 2027-01-01 from the GitHub REST API (`gh api repos/...`, last commit = newest commit on the default branch). Behaviour is quoted from READMEs, docs, source or issues read the same day; nothing was installed or run, so it is what each project claims or codes, not verified behaviour. None listed is archived.

## Table

| # | Project | Stars | Last commit | Mechanism | Submits? |
|---|---|---|---|---|---|
| 1 | feder-cr/Jobs_Applier_AI_Agent (AIHawk) | 32,991 | 2026-12-28 | Rust client + closed hosted service | after user's yes |
| 2 | career-ops-hq/career-ops | 92,244 | 2026-12-31 | Agent CLI skill + Playwright | never |
| 3 | GodsScion/Auto_job_applier_linkedIn | 3,109 | 2026-09-10 (pushed 11-08) | Selenium | yes by default; stop flags |
| 4 | Pickle-Pixel/ApplyPilot | 1,945 | 2026-03-08 (stale ~10 months) | Claude Code + Playwright MCP | yes; `--dry-run` |
| 5 | neonwatty/job-apply-plugin | 155 | 2026-12-28 | Claude Code/Codex plugin, Claude in Chrome | stops at Review; opt-in |
| 6 | azizu06/job-agent | 10 | 2026-12-25 | Claude Code plugin, chrome-devtools MCP on own Chrome | off by default |
| 7 | parteekahlawat/job-apply-agent | 1 | 2026-12-23 | Claude Code scheduled tasks + Claude in Chrome | yes, unattended |
| 8 | fadii-99/job-apply-skill | 6 | 2026-11-21 | Claude Code + Playwright MCP extension | yes, after read-back; `dry_run` |
| 9 | tanmayarya29/qwikapply | 3 | 2027-01-01 | Own MV3 Chrome extension + API | user, or opt-in per site |
| 10 | rrodriperezz/claude-job-applier | 1 | 2026-12-22 | Claude Code skill + Claude in Chrome | configurable at setup |
| - | wodsuz/EasyApplyJobsBot | 843 | 2026-12-25 | Selenium | yes; `dryRun` |
| - | nicolomantini/LinkedIn-Easy-Apply-Bot | 1,168 | 2026-12-09 | Selenium | yes |

## 1. AIHawk (formerly Auto_Jobs_Applier_AIHawk)
https://github.com/feder-cr/Jobs_Applier_AI_Agent (created 2024-08; old names redirect here)
- Changed: was a local browser bot; now Rust client whose job finding and sending service "is not in this repository" (README). First 25 applications free, then $0.06 each (project's claim).
- Platforms: companies' application forms. Answers: from resume; asks if the resume does not answer.
- Submit: "Nothing is submitted until you say yes"; reports whether the site confirmed; some sites save a draft while reading.
- CAPTCHA/login: issue 1563 quotes the system prompt: tick-box CAPTCHA is clicked; image puzzle or login wall ends as `blocked`.
- Failures: login-wall rule overrode Workday/iCIMS account steps https://github.com/feder-cr/Jobs_Applier_AI_Agent/issues/1563 (2026-11, closed). Old bot (2024, >2 years context): unable to apply after clicking Easy Apply /issues/313; viewing and not applying /issues/418.

## 2. career-ops
https://github.com/career-ops-hq/career-ops
- Platforms: any form the user opens; scanning across ATS providers. Answers: drafts every field from CV and profile, scans for knock-out questions first, re-checks required fields before each Next.
- Submit: never ("You press Submit"; `modes/apply.md` stops before Submit/Send/Apply). Login: never logs into the employer ATS portal. CAPTCHA: candidate solves it.
- Site-specific notes in `modes/apply.md` (project's observations): Ashby "may reject submission as possible spam from a Playwright-controlled browser" even when a person clicks Submit; Lever hCaptcha fires on programmatic checkbox/radio clicks.
- Failures: answers can be silently rewritten, record of what was sent lost https://github.com/career-ops-hq/career-ops/issues/3430 (closed); answers lost when tab closes /issues/2994 (open); guard against indirect form submission questioned /issues/6821 (closed). Open RFC for candidate-free auto-apply: /issues/7511.

## 3. Auto_job_applier_linkedIn (GodsScion)
https://github.com/GodsScion/Auto_job_applier_linkedIn
- Selenium, LinkedIn Easy Apply only. Answers: `config/questions.py` fixed values plus optional AI; code comment says "Never guess" on selects, though config comment says False "will answer randomly" (conflict, both kept).
- Submit: `stop_before_submit = False` default in settings; `pause_before_submit = True` in questions.py but forced False in one code path (runAiBot.py ~line 71).
- Login: types stored credentials, falls back to manual login. CAPTCHA: unknown (grepped runAiBot.py, settings, questions for captcha/checkpoint: no hit).
- Failures: not working /issues/27; not applying to any job /issues/11; fails to open LinkedIn /issues/79 (2026-01, open). Base: https://github.com/GodsScion/Auto_job_applier_linkedIn

## 4. ApplyPilot
https://github.com/Pickle-Pixel/ApplyPilot
- LinkedIn, Indeed, Glassdoor, ZipRecruiter, Google Jobs, 48 Workday portals, 30 career sites. AI answers screening questions; submits.
- CAPTCHA: README claims solving through a paid third-party solver (claim only, not examined). Without it, fails. Login: README of this tool does not say; issue 56 reports Workday/Indeed asking for Google login.
- Failures: "NO RESULT" after 3s on apply https://github.com/Pickle-Pixel/ApplyPilot/issues/18 (open); prompt injection from job descriptions + Chrome profile cloning /issues/40 (open); login via Google not handled /issues/56 (closed).
- Field report /issues/22 (2026-02): 1,503 jobs discovered, 112 applied (one user, with own fixes).

## 5. neonwatty/job-apply-plugin
https://github.com/neonwatty/job-apply-plugin
- LinkedIn Easy Apply, Greenhouse, Ashby, Lever, Rippling, Workday. Answers: local store of facts and answers; sensitive answers retained only with separate consent; missing info goes to "Needs Attention".
- Submit: stops at Review by default; "Submit after approval" opt-in (v1.3.11+). Login: manual by default; opt-in guided Google sign-in. CAPTCHA: left to user; has an off-by-default setting claiming agent completion (claim only).
- Failures: no apply-flow failure issues found. Only engineering ones, e.g. native Windows store activation https://github.com/neonwatty/job-apply-plugin/issues/233.

## 6. azizu06/job-agent
https://github.com/azizu06/job-agent
- Greenhouse, Ashby, Lever, Workday, other employer portals; feed is JobRight; never automates LinkedIn/social sites. Runs in your Chrome (144+, remote-debugging prompt per connection).
- Answers: standing-answers.yaml; free text drafted from resume/JD with inferred sentences listed; postings forbidding AI are never auto-submitted.
- Submit: `auto_submit` off by default; with it on, presses Submit within daily and per-company caps. CAPTCHA: parks the filled tab, notifies, moves on. Login: tries Sign in with Google/Microsoft/LinkedIn or saved login, else parks.
- Failures: no bug issues (1 open item is not an issue). Documented in docs/troubleshooting.md (https://github.com/azizu06/job-agent/blob/main/docs/troubleshooting.md): portal ignores a filled field; resume upload "not within any of the configured workspace roots"; "Most jobs park as Needs you: sign-in".

## 7. parteekahlawat/job-apply-agent
https://github.com/parteekahlawat/job-apply-agent (created 2026-12-23, one commit day)
- 15 portals (LinkedIn, Naukri, Indeed, Wellfound, Instahyre, Greenhouse, Workable, Glassdoor, ...). Claude in Chrome; coordinator + one fresh sub-agent per portal, state.json resume.
- Answers: unknown questions answered with "honest, closest answer"; never waits. Submits unattended. Never logs in (user keeps sessions); CAPTCHA or logout stops that portal.
- Author claim: about 250 applications across 11 portals in about 4.5 hours (one run).
- Failures (docs/LESSONS_LEARNED.md, not issues; repo has none): single agent ran out of context after ~4 minutes and 1-2 applications; portals prefilled wrong last name, education, resume; reCAPTCHA at submit on Indeed/Glassdoor. https://github.com/parteekahlawat/job-apply-agent/blob/main/docs/LESSONS_LEARNED.md
- Also: Claude in Chrome must be set not to ask per action or an unattended run stalls (README).

## 8. fadii-99/job-apply-skill
https://github.com/fadii-99/job-apply-skill
- LinkedIn Easy Apply, Greenhouse/Lever/Ashby/Workable/SmartRecruiters, email-only postings. User's own Chrome via Playwright Extension.
- Answers: saved answers; unknown question pauses for user. Submit: read-back of every field, then submits; `dry_run`; 10/day cap. CAPTCHA/login: pauses, waits for `go`, or `skip` to manual list.
- Failures: none reported (no issues). Unproven.

## 9. qwikapply
https://github.com/tanmayarya29/qwikapply (created 2026-12-24, about a week old)
- Greenhouse, Lever, Ashby, Workable server-side; login-walled sites via extension.
- Answers: profile + saved answers; new questions land in an inbox; work permit, visa, legal, demographic, consent, signature are left to the user.
- Submit: "The extension fills, you decide"; optional apply-by-itself; LinkedIn user presses Submit per extension README (issue 184 title mentions LinkedIn Easy Apply submit: conflict, both kept). Counts as submitted only on a confirmation page.
- CAPTCHA ("human check"): left to user. Login: optional saved-login sign-in and account creation, off by default.
- Failures: Easy Apply stalled on unknown questions https://github.com/tanmayarya29/qwikapply/issues/130; Instahyre click missed, "unconfirmed" /issues/138 (both closed 2026-12).

## 10. rrodriperezz/claude-job-applier
https://github.com/rrodriperezz/claude-job-applier
- LinkedIn Easy Apply, Greenhouse, Ashby, Lever, Workable, Recruitee, SmartRecruiters; `claude --chrome`. One-page CV per posting.
- Answers: profile; setup asks up to 8 questions. Submit: "submits it, or shows it to you first if you prefer". Login: uses your open session. CAPTCHA: does not solve; creates no accounts. 10-15 Easy Apply a day cap.
- Failures: none reported (only a dependency PR). Unproven.

## Older Selenium LinkedIn bots (short)
- https://github.com/wodsuz/EasyApplyJobsBot : submits unless `dryRun`; stored login; CAPTCHA unknown (no issue hit, no code hit). Failures: login NoSuchElementException /issues/145 (2026-12-28, open); phone number not filled /issues/71 (2024).
- https://github.com/nicolomantini/LinkedIn-Easy-Apply-Bot : stored login; answers from qa.csv; submits; CAPTCHA unknown (no code hit). Failures: question selectors /issues/184 (2024-12); login function /issues/181 (2024-11).

## Other signals
- AbhishekMandapmalvi/AutoApply (22 stars, https://github.com/AbhishekMandapmalvi/AutoApply) has open tasks to delete LinkedIn and Indeed apply and the old bot loop (/issues/167), remove stored portal passwords (/issues/122), and gated unattended submit on the share of forms with no human check (/issues/187). Reason for retiring LinkedIn was not read.
- browser-use/browser-use (124,838 stars, 2026-12-26) is a library, not an applier. Form-filling issues: only first sentence of work experience filled https://github.com/browser-use/browser-use/issues/4351; some file uploads fail /issues/3046.

## Compared with our design
Same as gimme-job: fact-bank-only tailoring (career-ops, ApplyPilot, azizu06). We have no apply stage. No project read here covers the whole ask (apply + mail + Gmail labelling + KPI dashboard); closest claimed: Zmx1122/claude-job-autopilot (12 stars, 2026-11-30, Gmail-driven Notion tracker; README not studied).

## Takeaways for our design
- Claude in Chrome / own-Chrome apply already exists several times (projects 5, 6, 7, 10); borrow rather than invent: parked tabs for CAPTCHA/sign-in (6), answer store with consent (5), read-back before submit (8).
- "Nothing manual" is not what any mature project promises: 2 and 5 stop before submit by default, 6 parks CAPTCHA/sign-in. Plan a "needs you" queue (6).
- Count submitted only on a confirmation page or email (2, 9), and store the exact answers immutably (2, issue 3430).
- Coordinator plus fresh agent per portal, state on disk (7).
- Job text is untrusted input to an agent holding logged-in sessions (4, issue 40); Ashby may flag automated browsers as spam (2).

## Gaps: not found
- No measured success or interview rate for any tool; throughput figures are single-author claims.
- CAPTCHA behaviour unknown for GodsScion, wodsuz, nicolomantini.
- No apply-flow failure issues for projects 5, 6, 8, 10 (small or young); 6 and 7 rely on their own docs.
- Nothing was run; LinkedIn/Indeed terms of service and account-ban reports not researched; Reddit not searched.
- GitHub search covered repos pushed since 2026-07 by a few queries, sorted by stars; not exhaustive. zapplyjobs/job-auto-apply, feritzcan2/AutoJob, Zmx1122, MadsLorentzen/ai-job-search (now ai-job-search-dev, 77,579 stars) seen but not studied.
