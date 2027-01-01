# Auto-apply factory: research synthesis (2027-01-01)

Workflow wf-20270101-1710-cfe9. Nothing was run: no tool, form or mailbox; one headless load of the SmartRecruiters form. Labels: anecdote, issue, vendor claim, search extract, our proposal.

## A. Answer first

- A daily run that finds, applies, logs, mails and labels is possible only on employer forms with no account, when no challenge appears. Greenhouse, Lever, Ashby and SmartRecruiters each have a bot check. Unproven until spike 1.
- "Nothing manual" for every job is not realistic.
- The honest shape: auto-submit on the clean path, a "needs you" queue for the rest.
- LinkedIn and Indeed: find jobs there, never auto-apply there.
- The largest unknown is an unattended submit with Claude in Chrome. A spike comes first.
- High-volume tracker users more often got at least one interview, at a lower rate per application (correlation). For auto-apply tools no gain is shown: 9% of 68 users reported more interviews, 25% fewer.
- Bans on LinkedIn and Indeed are written policy. How often accounts are restricted is unknown.

## B. 1 Prior art

Stars and last commit read 2027-01-01. Behaviour is what each project claims or codes. We ran none of them. "Not seen" means the evidence does not say.

| Project | Stars / last commit | Driver | How it answers | Submits? | CAPTCHA and login | Main failure |
|---|---|---|---|---|---|---|
| [AIHawk](https://github.com/feder-cr/Jobs_Applier_AI_Agent) | 32,991 / 2026-12-28 | Rust client, closed hosted service | resume, else asks | after user's yes | clicks a tick-box; puzzle or login wall = blocked | [Workday/iCIMS account steps](https://github.com/feder-cr/Jobs_Applier_AI_Agent/issues/1563) |
| [career-ops](https://github.com/career-ops-hq/career-ops) | 92,244 / 2026-12-31 | agent skill, Playwright | drafts from CV | never | user does both | [sent answers lost](https://github.com/career-ops-hq/career-ops/issues/3430) |
| [GodsScion](https://github.com/GodsScion/Auto_job_applier_linkedIn) | 3,109 / 2026-09-10 | Selenium (LinkedIn) | fixed file, optional AI | yes by default | stored login; CAPTCHA unknown (code grep) | [not applying](https://github.com/GodsScion/Auto_job_applier_linkedIn/issues/11) |
| [ApplyPilot](https://github.com/Pickle-Pixel/ApplyPilot) | 1,945 / 2026-03-08 (stale) | Claude Code, Playwright MCP | AI | yes | claims a paid solver (not examined); Google login issues | [Workday login walls](https://github.com/Pickle-Pixel/ApplyPilot/issues/22) |
| [job-apply-plugin](https://github.com/neonwatty/job-apply-plugin) | 155 / 2026-12-28 | Claude in Chrome | stored facts; gaps go to "Needs Attention" | stops at Review; opt-in | left to user by default | not seen |
| [job-agent](https://github.com/azizu06/job-agent) | 10 / 2026-12-25 | chrome-devtools MCP | standing answers, drafted text | off by default | parks the tab | [sign-in parks most jobs](https://github.com/azizu06/job-agent/blob/main/docs/troubleshooting.md) |
| [job-apply-agent](https://github.com/parteekahlawat/job-apply-agent) | 1 / 2026-12-23 | Claude in Chrome, scheduled | "closest answer", never waits | yes, unattended | stops that portal | [context ran out; wrong prefills](https://github.com/parteekahlawat/job-apply-agent/blob/main/docs/LESSONS_LEARNED.md) |
| [job-apply-skill](https://github.com/fadii-99/job-apply-skill) | 6 / 2026-11-21 | Playwright MCP extension | saved answers, else pauses | yes, after read-back | pauses | none reported, unproven |
| [qwikapply](https://github.com/tanmayarya29/qwikapply) | 3 / 2027-01-01 | own Chrome extension | profile, saved answers; legal left to user | user, or opt-in | CAPTCHA to user | [stalls on unknown questions](https://github.com/tanmayarya29/qwikapply/issues/130) |
| [claude-job-applier](https://github.com/rrodriperezz/claude-job-applier) | 1 / 2026-12-22 | Claude in Chrome | profile, setup questions | set at setup | no CAPTCHA solving, no accounts | none reported, unproven |

Lessons to borrow:
- One fresh agent for each job or portal, state on disk ([job-apply-agent](https://github.com/parteekahlawat/job-apply-agent)).
- An answer store ([job-apply-plugin](https://github.com/neonwatty/job-apply-plugin)); read back before submit ([job-apply-skill](https://github.com/fadii-99/job-apply-skill)).
- Count "submitted" only on a confirmation page or mail ([qwikapply](https://github.com/tanmayarya29/qwikapply), [career-ops](https://github.com/career-ops-hq/career-ops)).
- Keep an unchangeable copy of the answers sent ([issue 3430](https://github.com/career-ops-hq/career-ops/issues/3430)). Park and go on ([job-agent](https://github.com/azizu06/job-agent)).

Confidence: medium. Repo facts were read directly, but nothing was run and the search was not exhaustive.

## C. 2 Results

- [Huntr Q3 2026](https://huntr.co/research/job-search-trends-q3-2026) (self-logged): 11-20 applications, 8.0% interviews per application; over 100, 2.4%. But 72.0% of the high group got at least one interview, against 47.8%. Not causal. Huntr "cannot measure mass-apply or auto-apply tools".
- Anecdote: [819 auto-applications](https://jobsearchwithai.substack.com/p/i-let-ai-apply-to-819-jobs-for-me) (2025-10-03), 71 responses, 5 interviews.
- Anecdote: [about 1,100 forms](https://dev.to/cryptopunk_dz2_bd054446a6/a-robot-rang-550-doorbells-three-doors-opened-47nl) (2026-12-24), 553 reached submit. Stops: 380 unanswered questions, 130 CAPTCHAs, 29 form errors.
- Vendor claim: [FastApply](https://blog.fastapply.co/mass-apply-to-jobs-with-ai-2026) (September 2026), 30.2% of 127,964 attempts submitted; 4.7% duplicates.
- Survey, read from secondary pages: [68 auto-apply users](https://scowter.com/guides/auto-apply-statistics) (Huntr, October 2026): 9% more interviews, 49% same, 25% fewer, 18% unsure; 59% stopped.
- Bans: the policy is clear ([LinkedIn](https://www.linkedin.com/help/linkedin/answer/a1341387), [Indeed](https://www.indeed.com/legal)); the rate is unknown.
- Employer side: [Greenhouse limits](https://support.greenhouse.io/hc/en-us/articles/24412757660443-Set-application-limits-for-job-posts), [Ashby limits](https://docs.ashbyhq.com/application-limits), [Ashby spam check](https://docs.ashbyhq.com/job-board-application-spam-protection). Vendor claim: [hackajob](https://hackajob.com/employer/reports/whos-really-applying) (2026-09-17) asked ID checks of all applications referred by an AI job-application agent.
- Reddit, anecdotes, only 2 threads read in full: [Workday gave no interviews](https://www.reddit.com/r/recruitinghell/comments/1yf8w3y/reminded_why_i_skip_workday_applications/) (2026-12-07); [a recruiter got 1,200 applicants in a weekend, 127 met basic criteria](https://www.reddit.com/r/recruitinghell/comments/1tt50ml/autoapplying_bots_are_killing_honest_job_seekers/) (2026-05-31).

Conclusion: apply to targeted jobs, at low volume, with a quality gate first. The daily cap is a setting, not a proven number.

Confidence: low for effect on interviews (self-logged, anecdote, vendor data); high that the platform bans exist.

## D. 3 Apply surfaces

Live pages show one sample per platform; employers configure them. "Auto" means: submit, and park on any challenge. Lever is the least certain.

| Platform | Account | CAPTCHA or code | Upload | Questions | Public submit API | Limits | Verdict |
|---|---|---|---|---|---|---|---|
| [Greenhouse](https://job-boards.greenhouse.io/greenhouse/jobs/8501508) | none | invisible reCAPTCHA; [emailed code](https://support.greenhouse.io/hc/en-us/articles/115005448066) possible | pdf, doc, docx, txt, rtf; 100 MB | [public GET](https://docs.greenhouse.io/job-board.html) | needs employer key | employer-set | auto (unproven) |
| [Lever](https://jobs.lever.co/palantir/6ed76ce8-4156-4b60-b120-403538bd66cd/apply) | none | hCaptcha on submit, [can fire on checkbox or radio clicks](https://github.com/career-ops-hq/career-ops/blob/main/modes/apply.md) (project's observation, Playwright); code: unknown (not submitted) | 100 MB; types unknown (page HTML and help tried) | on the apply page | [needs employer key](https://github.com/lever/postings-api) | [repeat block, optional](https://help.lever.co/s/article/Blocking-repeat-applications) | auto (unproven) |
| [Ashby](https://jobs.ashbyhq.com/ashby/7458d4e9-da2e-47bd-98cb-adfda43d42b2/application) | none | reCAPTCHA; [spam check](https://docs.ashbyhq.com/job-board-application-spam-protection) | [50 MB](https://docs.ashbyhq.com/application-forms) | browser only | [needs employer key](https://developers.ashbyhq.com/reference/applicationformsubmit) | [employer-set, by email](https://docs.ashbyhq.com/application-limits) | auto (unproven) |
| [SmartRecruiters](https://jobs.smartrecruiters.com/oneclick-ui/company/smartrecruiters/publication/c0c2d4ca-a7f5-4a74-b314-712cc146e0fb) | none | DataDome bot check; code: unknown (not submitted) | 10 MB on form | per job, browser only | [needs partner token](https://developers.smartrecruiters.com/docs/application-api) | unknown (API docs and search) | auto (unproven) |
| [Workday](https://nvidia.wd5.myworkdayjobs.com/en-US/NVIDIAExternalCareerSite/job/Taiwan-Hsinchu/Manager--Manufacturing-Development-Engineering_JR2031416/apply/applyManually) | required on sample | CAPTCHA unknown (sign-in page, docs); email activation on some ([2022 university guide](https://hr.virginia.edu/sites/default/files/TALENT%20COE/Recruitment-Staffing/REC-Applicant-Process-External-2022.pdf), search extract) | [5 MB, practitioner](https://www.remotejobassistant.com/blog/workday-ats-resume-guide) | browser only (public GET returned 422) | unknown (REST docs searched) | unknown (admin guide, FAQs) | needs you |
| [iCIMS](https://community.icims.com/articles/HowTo/Candidate-Guide-to-the-iCIMS-Talent-Platform) | required | [hCaptcha, practitioner](https://github.com/shbernal/atsfill/pull/146) | device or cloud; types unknown (guide; no live page resolved) | unknown (no documented endpoint) | unknown ([API page](https://developer-community.icims.com/applications/applicant-tracking/job-portal) has no submit call) | unknown (candidate guide) | needs you |
| [LinkedIn Easy Apply](https://www.linkedin.com/help/linkedin/answer/a512388) | required | unknown (2 help pages); bots report checkpoints | [under 2 MB advised](https://www.linkedin.com/help/linkedin/answer/a510363/upload-your-resume-to-linkedin) | browser only (no public GET found) | none for candidates | [daily cap, no number](https://www.linkedin.com/help/linkedin/answer/a8068422) | find only, user submits |
| [Indeed Apply](https://support.indeed.com/hc/en-us/articles/204652920-Applying-for-a-Job-on-Indeed) | required (a partner doc shows signed-out use) | email or phone check possible | pdf, doc, docx, rtf, txt; resume-only size unknown (apply, cover-letter, partner docs); [15 MB per application](https://docs.indeed.com/indeed-apply/screener-questions) | [screener questions](https://docs.indeed.com/indeed-apply/screener-questions), no public GET found | none for candidates | [daily cap, no number](https://www.indeed.com/help/job-seekers/articles/360028540531-indeed-job-seeker-guidelines) | find only, user submits |
| [hiring.cafe](https://hiringcafe.com/documentation/hiringcafe-claude-connector) | optional | none documented (a fetch got Cloudflare 403) | employer's form; own limits unknown (terms, privacy, docs) | employer's form | none; connector is read-only | none found in terms, privacy | source only, via MCP; [one job per company, 25 per call](https://moonuel.github.io/semantic-career-map/research-reports/015-hiringcafe-mcp/) (practitioner); direct links disputed (spike 3) |

Word for word, read 2027-01-01:
- [LinkedIn help](https://www.linkedin.com/help/linkedin/answer/a1341387) (relative date): no "unauthorized third party software, including \"crawlers\", bots, browser plug-ins/extensions, or AI agents that copy data, modify the appearance of, or automate activity". "authorized agentic tools" are permitted. [User Agreement](https://www.linkedin.com/legal/user-agreement) (2025-11-03) 8.2 also bans scraping by scripts.
- [Indeed terms](https://www.indeed.com/legal) (2026-12-30) A.3.5: "Use of any automation, scripting, or bots to automate the Indeed Apply process outside of Indeed's official vendors and tooling is prohibited."
- [hiring.cafe terms](https://hiringcafe.com/terms-and-conditions) (2026-10-27): "You must not: Republish material from HiringCafe; ... Reproduce, duplicate, or copy material". So take the job description from the employer page.
- [MyGreenhouse agreement](https://my.greenhouse.io/users/agreement) (2025-01-29) 3(z): no "automated means, including spiders, robots, crawlers, or similar means or processes to access or use the Services." Not shown to cover no-account employer forms.

Plan rules (our proposal): the evidence supports keeping [decision D7](../../../plan.md) (LinkedIn only through APIs) and adding Indeed. The existing "never submit, never send (Gmail read-only)" rule must change: submit on employer forms only; send to yourself only; label. Candidate terms for Lever, Ashby and Workday were not read in primary text.

Confidence: high for the bans, accounts and submit keys; medium for per-form limits and checks (one sample each); low for iCIMS.

## E. 4 Claude in Chrome

Documented ([Chrome page](https://code.claude.com/docs/en/chrome)):
- Runs with `claude --chrome`, uses your logged-in browser, needs a claude.ai login (no API key or setup token).
- Uploads files, 10 MB per upload. Pauses on a login page or CAPTCHA for you.
- [Rules](https://support.claude.com/en/articles/12902446) (they name Claude Code): never create accounts; "explicit user permission" to enter potentially sensitive information, in every permission mode.
- [Anthropic](https://support.claude.com/en/articles/12902428): prompt injection is the biggest risk, "not zero"; consider a separate browser profile.

Not documented: `-p` with `--chrome` (it does start, per [issue 116657](https://github.com/anthropics/claude-code/issues/116657)); locked screen; Chrome in a Desktop Code scheduled task; whether submit or accepting terms needs permission; what "sensitive" covers.

Known bugs (open issues): [116657](https://github.com/anthropics/claude-code/issues/116657) resume drops Chrome tools; [110465](https://github.com/anthropics/claude-code/issues/110465) prompt on every action; [109327](https://github.com/anthropics/claude-code/issues/109327) may drive Chrome on another computer; [113224](https://github.com/anthropics/claude-code/issues/113224) connection drops; [112747](https://github.com/anthropics/claude-code/issues/112747) uploads inside iframes, title only.

| Topic | Claude in Chrome | Playwright, persistent profile |
|---|---|---|
| Login | your Chrome profile's sessions | its own saved profile ([README](https://github.com/microsoft/playwright-mcp)) |
| Upload | yes, 10 MB | yes, absolute paths |
| Unattended | unproven | used by hobby projects ([report](https://github.com/Pickle-Pixel/ApplyPilot/issues/22)), not measured by us |
| Speed and tokens ([vendor benchmark](https://bopbop.dev/benchmarks), small sample) | 28/32, 109.9k tokens, 38.8 s | 32/32, 84.8k tokens, 27.0 s |
| Bot checks | login and CAPTCHA pause | [Ashby may reject it as spam](https://github.com/career-ops-hq/career-ops/blob/main/modes/apply.md) (project's observation) |
| Default profile | not affected by the debug-port rule (our reading) | [Chrome 136+ blocks remote debugging on it](https://developer.chrome.com/blog/remote-debugging-port); use a separate profile |

Confidence: medium for what is documented; low for unattended behaviour (never tested).

## F. 5 Mail

| Need | [claude.ai Gmail connector](https://support.claude.com/en/articles/10166901-use-google-workspace-connectors) | [Composio Gmail](https://docs.composio.dev/toolkits/gmail) |
|---|---|---|
| Search, label, send | yes (label and search tools listed in a session) | yes |
| New-mail trigger | none found | yes, needs a webhook |
| Unattended | claude.ai login only, tools need allow rules ([MCP doc](https://code.claude.com/docs/en/mcp)); send asks outside Auto mode | [API key](https://docs.composio.dev/docs/agent-setup/unattended-authentication) after one Google consent |
| Cost | none stated | [free tier 10,000 calls a month](https://composio.dev/pricing) |

- A daily sweep covers the ask. A [trigger does not backfill](https://docs.composio.dev/docs/setting-up-triggers/troubleshooting) and adds an endpoint.
- Classes (our proposal, based on [two](https://github.com/harshrc1357/job-tracker) [trackers](https://github.com/Haolinc/job-tracker)): received, rejected, interview, assessment, offer, other.
- Match order: thread id, then company plus role, else a review list. Never move a stage back ([rules](https://github.com/harshrc1357/job-tracker/blob/main/docs/linking-scenarios.md)).
- The application log written at apply time is what mail is matched to.
- No verified accuracy figure exists in what we read.
- `--bare` skips MCP and will become the `-p` default ([headless doc](https://code.claude.com/docs/en/headless)).

Confidence: medium. Tool features are documented; no mailbox was touched and accuracy is unknown.

## G. 6 Schedule and dashboard

| Schedule option | Reaches local Chrome | Conditions | Catch-up |
|---|---|---|---|
| [Desktop Code local task](https://code.claude.com/docs/en/desktop-scheduled-tasks) | docs silent | Mac awake, app open | one run, last 7 days |
| [Cowork task, "Require this computer"](https://support.claude.com/en/articles/12012173) | yes | awake, Desktop and Chrome open | not documented |
| [/loop](https://code.claude.com/docs/en/scheduled-tasks) | implied with --chrome | session open; expires in 30 days | none |
| [Cloud routine](https://code.claude.com/docs/en/routines) | docs silent; no local files | none | not documented |
| launchd or cron with `claude -p` | docs silent | awake, Chrome open, subscription login | not documented |

A [help page](https://support.claude.com/en/articles/13854387) says computer-made tasks move to the cloud, and that a task with a folder ("Require this computer") runs only with the Mac awake and Desktop open; the [Cowork docs](https://claude.com/docs/cowork/scheduled-tasks) agree. Risk for the runner-up: a moved task's runs can run commands on its folder files without approval.

Dashboard options: local HTML from JSONL (data stays local; our general knowledge, no source); [Google Sheets](https://developers.google.com/sheets/api/limits) (300 requests a minute per project, privacy not checked); [Notion](https://developers.notion.com/reference/request-limits) (180 a minute on non-Business plans, privacy not checked); [Claude artifacts](https://support.claude.com/en/articles/9487310-what-are-artifacts-and-how-do-i-use-them) (size limits conflict, check before sensitive data).

| KPI | Formula | Shown by |
|---|---|---|
| found | unique jobs seen | [Huntr](https://help.huntr.co/en/articles/10042709-maps-and-metrics) and [Teal](https://help.tealhq.com/en/articles/9509662-job-search-pipeline-widget) show saved jobs (Teal: search snippet) |
| qualified | jobs passing the quality gate | our proposal |
| applied | confirmed submits | Huntr, Teal |
| parked by reason | count of parked, per reason | our proposal |
| submit success rate | confirmed submits / attempts | our proposal |
| response rate | applications with a human reply / applied | our proposal (one [vendor listing](https://chromewebstore.google.com/detail/bpegnmohofjacifpnmbofdlffoacppjp) uses interviews / applications) |
| interview rate | applications with an interview / applied | Huntr, Teal |
| rejections | count | our proposal |
| offers | count | Huntr |
| no reply after N days | applied, no mail, older than N | Teal has a "No Response" close reason (search snippet) |
| days to first reply | first reply date minus apply date, median | Huntr names response time, no definition |
| cost per application | run cost / applied | our proposal |

Confidence: medium for schedule facts (docs); low for Chrome inside a scheduled run.

## H. 7 Answers

1. Fixed by you, never written by a model: right to work, sponsorship, salary, notice period, demographic questions, criminal record, legal attestations.
2. Fact bank plus a model: why this company, describe a project. Only facts in `facts.json`. The current fact gate checks a whole resume and blocks any short answer; an answer mode (numbers and skills checks, no locked-field check) must be built.
3. No fact: park, never guess. A posting that forbids AI: park ([job-agent](https://github.com/azizu06/job-agent) does this).

Canada, official:
- [Ontario ESA Part III.1](https://www.ontario.ca/laws/statute/00e41) (in force 2026-01-01): postings state pay or a range, disclose AI screening, say if the vacancy exists, and cannot require Canadian experience. Exceptions are by regulation, which we could not read; the employer-size threshold conflicts between secondary sources.
- [OHRC application forms](https://www.ohrc.on.ca/en/iv-human-rights-issues-all-stages-employment/4-designing-application-forms): forms should not ask, even indirectly, about protected grounds such as age, citizenship, disability or record of offences.
- [OHRC interviewing](https://www.ohrc.on.ca/en/iv-human-rights-issues-all-stages-employment/5-interviewing-and-making-hiring-decisions): employers may ask if you are legally entitled to work in Canada.

No official source found: salary expectation, notice period, criminal-check consent, truth attestation, legal effect of AI-written or false answers.

Confidence: high for the quoted Ontario and OHRC text; medium for the three classes (our design rule).

## I. What stops full automation

| Blocker | Evidence | Practical response |
|---|---|---|
| LinkedIn and Indeed bans | [LinkedIn](https://www.linkedin.com/help/linkedin/answer/a1341387), [Indeed](https://www.indeed.com/legal) | find only; you submit |
| CAPTCHA | [pauses for you](https://code.claude.com/docs/en/chrome) | park, go on |
| Emailed code | [Greenhouse](https://support.greenhouse.io/hc/en-us/articles/115005448066) | park: the code checks that the person is there |
| Account creation, login walls | [prohibited](https://support.claude.com/en/articles/12902446) | needs-you queue |
| "Explicit permission" for sensitive data | [rules](https://support.claude.com/en/articles/12902446); a standing permission in the prompt is not documented as enough | spike 2; park if refused |
| Unattended Chrome bugs | [110465](https://github.com/anthropics/claude-code/issues/110465), [113224](https://github.com/anthropics/claude-code/issues/113224) | spike 1; user-started run until it passes |
| Mac asleep or Chrome closed | [Desktop tasks](https://code.claude.com/docs/en/desktop-scheduled-tasks) | keep awake, one catch-up run, safe to repeat |
| Run stalls on a permission prompt | [Desktop tasks](https://code.claude.com/docs/en/desktop-scheduled-tasks): waits until someone answers | allow rules, one watched "Run now" with "always allow", a time limit for each job |
| Anthropic's guidance and terms | [Cowork page](https://claude.com/docs/cowork/scheduled-tasks) advises against scheduling tasks that send messages or are hard to undo; [Consumer Terms](https://www.anthropic.com/legal/consumer-terms) bar automated access except by API key or explicit permission (no page says this covers Chrome runs) | you accept the risk or keep runs user-started |
| Unknown questions | [380 of the stops](https://dev.to/cryptopunk_dz2_bd054446a6/a-robot-rang-550-doorbells-three-doors-opened-47nl) (anecdote) | park, add your answer to the store |
| Employer limits, duplicates | [Greenhouse](https://support.greenhouse.io/hc/en-us/articles/24412757660443-Set-application-limits-for-job-posts), [Ashby](https://docs.ashbyhq.com/application-limits) | per-employer ledger |
| Prompt injection from job text | [Anthropic](https://support.claude.com/en/articles/12902428), [ApplyPilot 40](https://github.com/Pickle-Pixel/ApplyPilot/issues/40) | treat job text as data; separate profile |
| Ashby-type spam checks | [Ashby](https://docs.ashbyhq.com/job-board-application-spam-protection) | accept the rejection or submit yourself |
| False or unwanted attestations | [explicit-permission rule](https://support.claude.com/en/articles/12902446) | our judgement: fixed answers only; else park |

## J. Recommended choices

| Area | Pick | Reason | Runner-up | What would change it |
|---|---|---|---|---|
| Driver | Claude in Chrome, dedicated Chrome profile, the only browser with the extension connected to the account; one fresh agent per job | your preferred route; upload; pauses on checks; you finish a parked tab in the same window. The four auto platforms need no login; the profile has none of yours. The one vendor benchmark favours Playwright | Playwright with its own persistent profile, for technical faults only, never to get round a rule or bot check | spike 1 fails for technical reasons |
| Sources | [gimme-job scanners](../../../plan.md) for the four auto platforms first; LinkedIn and Indeed through the existing APIs to find, then resolve to the employer's form; add the hiring.cafe MCP connector | the four scanners exist, but the company slug list is empty (0 of 12): building it is the first source task. Indeed search is off by default. Matching a LinkedIn or Indeed hit to the employer form is new, unproven work (API providers' terms not researched) | hiring.cafe first | connector gives direct employer links and better coverage (spike 3) |
| Mail | claude.ai Gmail connector | gimme-job already uses a Gmail connection for read-only job alerts; no other party gets the inbox | Composio Gmail | the run must work without the subscription login |
| Schedule | one Claude Code Desktop local task a day, one catch-up run; same run does mail sweep and dashboard. Until spike 1 passes, you start it in an open `claude --chrome` chat | local files, catch-up; a run stalled on a prompt waits (allow rules, one watched "Run now") | Cowork task with "Require this computer" | spike 1 shows Chrome fails in a Desktop Code task |
| Dashboard | one local HTML file built by a script from JSONL | private, no service or limits | Google Sheets | you need it on your phone |
| Resume | PDF under 2 MB | fits every limit found | none | a form asks for another type |

## K. Spikes before build

| # | Spike | Pass mark |
|---|---|---|
| 1 | Unattended Chrome from a Desktop task and from `claude -p --chrome`, screen locked, on a non-localhost test form we own, selecting the right browser; then one real application per platform with you watching | both routes tried; prompts counted (zero to pass); upload, iframe and submit succeed |
| 2 | Does a standing permission let it fill name, phone, address, tick a consent box and an attestation, and submit? | done unattended with no refusal or prompt |
| 3 | hiring.cafe connector apply links | links reach the employer form |
| 4 | Gmail connector sends and labels in an unattended run | both done with no prompt |

Pass marks are our proposal.

## L. Questions for Keshav

1. Do you accept that LinkedIn and Indeed are never auto-submitted?
2. Do you give standing permission to submit and attest without review on the clean path?
3. What are your fixed answers, and the default for demographic questions?
4. A mail for each application, or one daily digest?
5. What daily cap?
6. Is a parked queue of some minutes a day acceptable?

## M. Skeptic verdicts

researcher:skeptic, agent a639fdcf623e509b6: [12 confirmed, 0 weak, 0 wrong](skeptic-claims.md).
1. LinkedIn bans unauthorized automation: confirmed.
2. Indeed bans automated apply outside its tools: confirmed.
3. Greenhouse, Lever, Ashby submit APIs need employer keys; Greenhouse questions are a public GET: confirmed.
4. Chrome pauses on login and CAPTCHA: confirmed; `-p` behaviour unstated.
5. Chrome uploads files up to 10 MB: confirmed; iframes untested.
6. No account creation; explicit permission for sensitive input: confirmed.
7. Docs silent on `-p --chrome`, but it runs: confirmed.
8. Desktop tasks need app open and awake, one catch-up; no Chrome with API key or setup token: confirmed.
9. Gmail connector searches, sends, labels; claude.ai login only: confirmed.
10. hiring.cafe connector is read-only: confirmed.
11. Huntr Q3 rates: confirmed, not causal.
12. Emailed codes, Ashby spam check, MyGreenhouse automation clause: confirmed; they depend on settings and scope.

A later synthesis check (researcher:skeptic agent aa85bbd59637e18ca) found [15 defects](skeptic-synthesis.md); this text was corrected after it.
Its warning: the design rests on unattended Chrome submits, which the docs neither permit nor forbid. Spike this first.

## N. Not found

- Any measured success or interview rate for an auto-apply tool; any independent study; any ban rate.
- LinkedIn and Indeed daily cap numbers.
- Chrome with a locked screen, in routines, or in Desktop Code tasks; per-action cost.
- A verified mail-classification accuracy; a connector mail trigger.
- Lever file types and code behaviour; Workday and iCIMS limits and CAPTCHA from official pages.
- The Ontario regulation text; official guidance on salary, notice and attestations.
- Candidate-term text for Lever, Ashby, Workday.

## O. Sources

All read 2027-01-01. Main links are inline above. Full notes with quotes and dates, in this folder: [prior art](evidence-prior-art.md), [results](evidence-results.md), [Reddit](evidence-reddit.md), [ATS](evidence-ats.md), [terms](evidence-terms.md), [Chrome and schedule](evidence-chrome-schedule.md), [driver practice](evidence-driver-practice.md), [mail](evidence-mail.md), [answers and dashboard](evidence-answers-dashboard.md), [skeptic](skeptic-claims.md).
