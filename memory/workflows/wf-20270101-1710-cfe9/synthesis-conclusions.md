# Conclusions for the synthesis (decided by boss:researcher)

Evidence folder: /Users/keshav/Projects/sage/context/gimme-job/library/research/auto-apply-2027-01/
Where files differ, skeptic-claims.md wins. Write the sections in this order.
Simple words, active voice, short sentences. Each fact has its link inline. Sections 1-7 each end with
"Confidence: high, medium or low" and the reason. Keep dates. Mark anecdote, vendor claim and search extract.
If an evidence file does not support a conclusion below, leave it out and report it.

A. "Answer first" (8-10 lines). A daily run that finds jobs, applies, logs, mails and labels is realistic only for
employer forms with no account and no challenge (Greenhouse, Lever, Ashby, SmartRecruiters). "Nothing manual" for
every job is not realistic. The honest shape: auto-submit on the clean path, a "needs you" queue for the rest, and
find but never auto-apply on LinkedIn and Indeed. The largest unknown is unattended Chrome submit; a spike comes first.

B. "1 Prior art". Compact table of the 10 projects: stars, last commit, driver, how it answers, submits?, CAPTCHA and
login, main failure. Lessons: one fresh agent for each job or portal with state on disk; an answer store; read back
before submit; "submitted" only on a confirmation page or mail; an unchangeable copy of the answers sent; park and go on.
We ran none of them.

C. "2 Results". More volume: a lower rate for each application, but more people get at least one interview (Huntr Q3
2026, primary link in skeptic-claims.md; not causal; does not measure auto-apply tools). Small auto-apply reports: 819
jobs and 5 interviews; 1,100 forms, 553 reached submit, with the stop reasons; FastApply 30.2% submitted; the 68-user
survey. Bans: the policy is clear, the rate is unknown. Employer limits and filters. Reddit items as anecdotes; say that
only 2 threads were read in full. Conclusion: targeted, low volume, quality gate first; the cap is a knob, not a proven number.

D. "3 Apply surfaces". One table, 9 platforms, columns: account, CAPTCHA or code, upload, questions, public submit API,
limits, verdict. Verdicts: Greenhouse, Lever, Ashby, SmartRecruiters = auto, park on a challenge; Workday, iCIMS = needs
you (account); LinkedIn, Indeed = find only, the user submits; hiring.cafe = source only, read by its MCP connector.
"unknown" cells say what was tried. Then the dated word-for-word quotes of LinkedIn, Indeed, hiring.cafe (it bans
copying its content: take the description from the employer page) and MyGreenhouse. Then plan rules: the evidence
supports keeping D7 for LinkedIn and adding Indeed; "never submits" can change only for employer forms.

E. "4 Claude in Chrome". What is documented, what is not, known bugs (116657, 110465, 109327, 113224; 112747 by title
only), upload, rules on accounts and sensitive data, prompt injection. Table against Playwright with a persistent
profile: login, upload, unattended, speed and tokens (vendor benchmark), bot checks, Chrome 136 default-profile limit.

F. "5 Mail". The connector against Composio table. Classes: received, rejected, interview, assessment, offer, other.
Match order: thread id, then company plus role, else a review list; never move a stage back. No verified accuracy
figure. The application log written at apply time is what mail is matched to.

G. "6 Schedule and dashboard". The schedule table; the dashboard options; a KPI list with a formula for each: found,
qualified, applied, parked by reason, submit success rate, response rate, interview rate, rejections, offers, no reply
after N days, days to first reply, cost for each application. Say which trackers show which; mark the ones that are our
own proposal.

H. "7 Answers". Three classes. (1) Fixed by the user, never written by a model: right to work, sponsorship, salary,
notice period, demographic questions, criminal record, legal attestations. (2) Fact bank plus a model: why this company,
describe a project; only facts in facts.json; the fact gate runs on each answer. (3) No fact: park, never guess. Postings
that forbid AI: park. Canada: the official Ontario and OHRC points with links; say what has no official source.

I. "What stops full automation". Table: blocker, evidence, practical response. Rows: LinkedIn and Indeed bans; CAPTCHA;
emailed code (park: the code checks that the person is there); account creation and login walls; "explicit permission" for
sensitive data (a standing permission in the prompt is not documented as enough); unattended Chrome bugs; Mac asleep or
Chrome closed; Anthropic's Cowork page advises against scheduling tasks that send messages or are hard to undo, and the
Consumer Terms clause on automated access; unknown questions; employer limits and duplicates; prompt injection from job
text; Ashby-type spam checks; false or unwanted attestations.

J. "Recommended choices". One pick each, with reason, runner-up and what would change it.
- Driver: Claude in Chrome in a separate Chrome profile, one fresh agent for each job. Playwright with its own persistent
  profile is the fallback for technical faults only, never to get round a rule or a bot check.
- Sources: the gimme-job scanners for Greenhouse, Lever, Ashby and SmartRecruiters first; LinkedIn and Indeed through the
  existing APIs to find, then resolve to the employer's form; add the hiring.cafe MCP connector.
- Mail: the claude.ai Gmail connector: gimme-job already uses a Gmail connection and no other party gets the inbox.
  Composio Gmail is the runner-up and wins if the run must work without the subscription login.
- Schedule: one Claude Code Desktop local task each day (one catch-up run); the same run does the mail sweep and the
  dashboard. Until the spike passes, the user starts it in an open `claude --chrome` chat.
- Dashboard: one local HTML file built by a script from JSONL.
- Resume: a PDF under 2 MB.

K. "Spikes before build", each with a pass mark: (1) unattended Chrome from a Desktop task and from
`claude -p --chrome`, screen locked, on our own local test form: prompts, upload, iframe, submit; (2) whether a standing
permission lets it fill name, phone and address; (3) hiring.cafe connector apply links; (4) the connector sends and
labels without a prompt.

L. "Questions for Keshav": accept that LinkedIn and Indeed are never auto-submitted; standing permission to submit and
attest without review on the clean path; the fixed answers, and the default for demographic questions; a mail for each
application or one daily digest; the daily cap; is a parked queue of some minutes a day acceptable.

M. "Skeptic verdicts": the 12 claims, one line each, checked by researcher:skeptic agent a639fdcf623e509b6.
N. "Not found". O. "Sources": the main links with the read date.
