CLAIMS FAIL

# Skeptic check of synthesis.md (2027-01-01, wf-20270101-1710-cfe9, research attempt 1)

Read-only. Public GETs, one page view in Chrome (SmartRecruiters form, nothing typed), local code reads, one local run of `facts.py check` on a scratchpad file. synthesis.md was not edited. The 12 claims in skeptic-claims.md were not rechecked.

Verdict: FAIL. Three statements the design rests on are wrong against the repo (answer gate, reuse of scanners, "no challenge" forms), and the driver pick contradicts its own reason.

## 1. Done-when items

| # | Item | Result | Evidence |
|---|---|---|---|
| 1 | Questions 1-7 each have an answer, links, a confidence mark | MET | Sections B-H, lines 15-166; marks at 38, 53, 79, 102, 120, 151, 166. Line 151 rates schedule facts only, not the dashboard. |
| 2 | 9 platform rows, no blank cell, each "unknown" says what was tried | MET | Lines 61-69: 9 rows, all cells filled, each "unknown" has a bracket note. |
| 3 | Each blocker row has evidence and one practical response | NOT MET | Line 184 gives "no official source" in the evidence cell. |
| 4 | One pick each for driver, sources, mail, schedule, dashboard, with reason | MET (form) | Lines 190-194. The driver and sources reasons are defective: D2, D3. |
| 5 | 10+ claims with a skeptic verdict, source list, at most 250 lines | MET | 12 verdicts (lines 219-231), section O, `wc -l` = 247. |
| 6 | 5 primary sources listed with a quote each | MET IN PART | Section 3 lists them. Only one is quoted verbatim, because of a quotation limit; the others are close paraphrase with a locator. |

Numbers, dates and links: compared with the evidence files. Every link resolves to an evidence item (8 are written there in short form). Differences found are D11, D12, D15.

## 2. Load-bearing claims

| Verdict | Claim (line) | Evidence |
|---|---|---|
| WRONG | The fact gate runs on each answer (156) | D1, local run |
| WRONG | gimme-job scanners can be reused for the four auto platforms (191) | D2, config/companies.toml |
| WRONG | Greenhouse, Lever, Ashby, SmartRecruiters have no challenge (7) | Lines 61-64 of the same file |
| UNSUPPORTED | More volume gives more interviews for this factory (12) | D8 |
| HOLDS | Consumer Terms bar automated access except API key or permission (179) | source P1 |
| HOLDS | Cowork page advises against unattended send or hard-to-undo tasks (179) | source P2 |
| WEAK | SmartRecruiters needs no account (64) | source P3: one sample, first step only |
| HOLDS, incomplete | Lever has hCaptcha on submit (62) | source P4, D4 |
| HOLDS | Composio free tier 10,000 calls a month (111) | source P5 |
| HOLDS | Playwright 32/32 vs Chrome 28/32, tokens, seconds (98) | https://bopbop.dev/benchmarks (vendor) |
| HOLDS | Desktop task needs app open and Mac awake, one catch-up in 7 days (126) | https://code.claude.com/docs/en/desktop-scheduled-tasks |

## 3. Primary sources opened

- P1 Consumer Terms, https://www.anthropic.com/legal/consumer-terms, dated Oct 8 2025. Section 3 bars access by automated or non-human means (bot, script) unless through an API key or where Anthropic explicitly permits it.
- P2 Cowork scheduled tasks, https://claude.com/docs/cowork/scheduled-tasks. The warning box says not to schedule tasks that touch sensitive files, send messages for you, buy, or are difficult to undo.
- P3 SmartRecruiters form (via Chrome, the sample link on line 64). First step shows Easy Apply, optional Apply With Indeed, personal fields and a Next button; no sign-in. Later steps were not seen. A plain curl got HTTP 403 with a DataDome challenge.
- P4 Lever apply page (link on line 62), HTTP 200. The page loads hCaptcha and wires it to the submit button; the oversize message names 100MB; no `accept=` list.
- P5 Composio pricing, https://composio.dev/pricing. Free plan: $0, 10,000 tool calls a month, plus $2 one-time credit.

Also opened: https://code.claude.com/docs/en/chrome, /permission-modes, /headless; help articles 12902446 and 13854387; the hiring.cafe connector doc; career-ops `modes/apply.md`.

The one verbatim quote, Chrome doc, on two connected browsers: "Claude asks you to pick one when a browser action starts".

## 4. Defects, most harmful first

### D1. Line 156: the existing fact gate cannot check answers
- Wrong: "Only facts in `facts.json`. The fact gate runs on each answer."
- `facts.py check` is a resume gate. It blocks when any locked title, employer or date is missing from the text (`plugins/gimme-job/scripts/facts.py` lines 96-100). Run on a one-sentence answer it returned BLOCK with 12 "locked ... missing" entries. Every answer would be parked.
- Correct text: "Only facts in `facts.json`. The current fact gate checks a whole resume and blocks any short answer; an answer mode (numbers and skills checks, no locked-field check) must be built."

### D2. Line 191 (also 69, 203): "reuse" of the scanners finds nothing today
- Wrong: "gimme-job scanners for the four auto platforms first ... reuse".
- The Greenhouse, Lever, Ashby and SmartRecruiters scanners are per-company (`tenant = True`). They run only for `config/companies.toml` entries. All 12 entries have empty `ats` and `slug`. No run ledger in `memory/resume/runs` shows any of the four scanners. The plugin README (Limits) also says live endpoints were not hit while building. Indeed search is `enabled = false` in `config/knobs.default.toml` line 55.
- Correct text: "The four scanners exist but need a company slug list, which is empty (0 of 12); building that list is the first source task. Indeed search is off by default." "Resolve to the employer's form" (line 191) also has no evidence and no existing code was shown for it.

### D3. Line 190: the driver pick contradicts its reason
- Wrong: "separate Chrome profile" for the reason "your logins".
  - A separate profile does not hold your logins.
  - The four auto platforms need no account (lines 61-64); LinkedIn and Indeed are find-only; Workday and iCIMS are parked. Logins add nothing to the auto path.
  - A second profile with the extension is likely a second connected browser (my inference). The Chrome doc says an unchosen second browser makes Claude ask which one, which stalls an unattended run. Issue 109327 (line 91) is the same risk.
  - The reason omits that the only benchmark cited (line 98) favors Playwright.
- Correct text: keep the pick if wanted, with reason "your preferred route; upload; pauses on checks. Logins are not needed on the auto platforms. A separate profile has none of your logins; the run must select that browser before it starts (spike 1)."

### D4. Lines 62, 99, 190: a contrary Lever fact is left out
- career-ops `modes/apply.md` (section "Lever") reports that programmatic clicks on checkboxes or radio buttons raise an hCaptcha mid-form and block the rest of the fill. It is a project's observation with Playwright. evidence-prior-art.md item 2 has it; synthesis keeps only the Ashby half.
- Correct text, add to line 62 or 99: "Lever hCaptcha can fire on programmatic checkbox or radio clicks (project's observation, Playwright)." Lever "auto" is then the least certain of the four.

### D5. Lines 201-202: spikes 1 and 2 can pass and prove too little
- Spike 1 uses "our own local test form" with "zero" prompts. Auto mode allows Chrome navigation to localhost by default (permission-modes page), and a local form has no bot check or per-site approval. A pass does not carry to an employer site.
- Spike 2 tests name, phone, address only. It does not test submit, consent boxes or truth attestations, which question 2 (line 211) and "Granting authorizations" (permissions guide) turn on.
- Correct text: spike 1 "on a non-localhost test form we own; then one real application with you watching, per platform". Spike 2 "...fill them, tick a consent box and an attestation, and submit".

### D6. Lines 77 and 192: a second rule to change is missing
- Wrong: only the "never submit" rule is named. The plan also says the plugin never sends email and Gmail is read-only (`context/gimme-job/plan.md` lines 27 and 417; `agents/mail-worker.md` forbids send, draft, label). The user wants mail and labels.
- Correct text: "The existing 'never submit, never send (Gmail read-only)' rule must change: submit on employer forms only; send to yourself only; label." Line 192 "already uses a Gmail connection" should say "for read-only job alerts".

### D7. Line 7: "no challenge" is false for the four platforms named
- Wrong: "employer forms with no account and no challenge: Greenhouse, Lever, Ashby, SmartRecruiters". Table D lists a bot check for each (reCAPTCHA, hCaptcha, reCAPTCHA, DataDome). Line 11 also says unattended submit is unknown.
- Correct text: "is possible only on employer forms with no account, when no challenge appears (each of Greenhouse, Lever, Ashby, SmartRecruiters has a bot check). Unproven until spike 1."

### D8. Line 12: the headline on interviews overstates the evidence
- Wrong: "Expect more interviews in total from more volume, at a lower rate per application."
- The figures are self-logged tracker data on users who applied in volume, and Huntr says it cannot measure auto-apply tools (line 42). The one survey of auto-apply users (line 46) has 9% more, 49% same, 25% fewer.
- Correct text: "High-volume manual trackers got at least one interview more often, at a lower rate per application (correlation). For auto-apply tools no gain is shown: 9% of 68 users reported more interviews, 25% fewer."

### D9. Line 184: blocker row with no evidence
- Correct: cite what exists, for example the Ontario/OHRC text on what forms may ask (section H) or the permissions guide's explicit-permission rule, or mark the row "our judgement, no evidence".

### D10. Line 132: the "conflict" is misstated
- Help article 13854387 says computer-created tasks move to the cloud, and the same page says a task with a folder ("Require this computer") runs only while the computer is awake and Desktop is open. It agrees with the Cowork docs on that point.
- Omitted risk from the Cowork docs, which matters for the runner-up: after a task moves, its runs can run commands on the task folder files without approval.

### D11. Line 68: "size unknown" drops a known limit
- evidence-terms.md: Indeed allows 5 MB per question attachment and 15 MB per application including the resume. Correct: "resume-only size unknown; 15 MB per application".

### D12. Line 72: the word-for-word LinkedIn quote drops its qualifier
- The source bans "unauthorized" third-party software, then names bots, extensions and AI agents. The quote starts after "unauthorized" and reads as a ban on all. Correct: put "unauthorized third party software, including" back inside the quote.

### D13. Lines 69, 191, 203: a hiring.cafe conflict was dropped
- The connector doc says both that links go to the employer's application page and that "View job" opens the posting on HiringCafe. evidence-terms.md records a practitioner test where `applyUrl` is a HiringCafe URL, and robots.txt disallows `/viewjob/` and `/applyclick`. The doc also says one job per company, at most 25 per call.
- Correct: add those two limits and "whether links are direct is disputed (spike 3)".

### D14. Line 193: the stall on a permission prompt is omitted
- Desktop scheduled-task docs: a run stalled on a prompt waits until someone answers; allow rules and one "Run now" with "always allow" are the documented remedy. Add it to the schedule pick and to section I.

### D15. Lost marks and small wording
- Line 65: "email activation on some" is a search extract of a 2022 university guide; the mark is lost.
- Lines 138, 147: the Teal facts are snippet only.
- Line 118: the headless page says `--bare` "will" become the default in a future release, not "may".
- Line 87: the safety page says to consider a separate profile.
- Line 3: "no ... browser session" is not exact; evidence-ats.md records a headless browser load of the SmartRecruiters form.

## 5. Hidden assumptions
- A company slug list for the ATS scanners exists or is cheap to build.
- A scheduled, unattended session can choose the right Chrome when two are connected.
- A LinkedIn or Indeed hit can be matched to the employer's own form.
- "Pauses for you" on a CAPTCHA can be turned into "park and go on" with nobody present.
- One real application per platform behaves like a local test form.

## 6. Most dangerous problem
A planner would budget "reuse" for sources and answer checking, while the four ATS scanners have no companies to scan and the fact gate blocks every free-text answer.

## Not checked
- The 12 claims already verified; links other than those in section 3; Reddit threads; Huntr, hackajob, FastApply, Ontario and OHRC pages (compared with evidence files only).

## Recheck (attempt 2)

CLAIMS PASS (this replaces the attempt 1 verdict at the top). synthesis.md read again in full (249 lines). Read-only.

### Defects
| D | Result | Line | Note |
|---|---|---|---|
| D1 | fixed | 156 | States the gate blocks short answers and an answer mode must be built. |
| D2 | fixed | 192 | Slug list 0 of 12, Indeed off by default, employer-form matching marked unproven. |
| D3 | fixed | 191 | Reason no longer rests on logins; one connected browser; benchmark stated. |
| D4 | fixed | 57, 62 | Lever hCaptcha on checkbox or radio clicks added; the linked file was opened and supports it. |
| D5 | fixed | 202, 203 | Non-localhost form, watched real application, consent, attestation and submit. |
| D6 | fixed | 77, 193 | "Never submit, never send" rule change named; existing Gmail use marked read-only. |
| D7 | fixed | 7 | Bot checks stated; unproven until spike 1. |
| D8 | fixed | 12 | Correlation only; no gain shown for auto-apply tools. |
| D9 | fixed | 185 | Evidence link plus "our judgement". |
| D10 | fixed | 132 | No false conflict; the moved-task risk matches the Cowork docs. |
| D11 | fixed | 68 | 15 MB per application; the Indeed screener page says the same, with 5 MB per file. |
| D12 | fixed | 72 | The quote now starts at "unauthorized". |
| D13 | fixed | 69 | Limits and the link dispute added; the linked report supports both. |
| D14 | fixed | 179, 194 | Stall and remedy match the Desktop scheduled-task docs. |
| D15 | fixed | 3, 65, 87, 118, 138, 147 | All five marks and wordings corrected. |

### Done-when items 1-5
| # | Result | Evidence |
|---|---|---|
| 1 | met | Sections B-H, confidence at lines 38, 53, 79, 102, 120, 151, 166. |
| 2 | met | Lines 61-69, no blank cell, each "unknown" says what was tried. |
| 3 | met | Lines 172-185: each row has an evidence link and a response. |
| 4 | met | Lines 191-195, one pick each with a reason. |
| 5 | met | 12 verdicts (lines 221-232), section O, 249 lines. |

### New errors from the edits (2, neither changes a decision)
1. Line 65: the added 2022 UVA link is dead (HTTP 404 by curl and WebFetch). The fact holds: the current copy says a verification email must be clicked to activate the account. Use https://hr.virginia.edu/sites/default/files/TALENT%20COE/Workday/REC-Applicant%20Process%20External.pdf and drop "2022". evidence-ats.md has the same dead link.
2. Line 235: "Its warning" now follows the line 234 sentence about the later check, so it reads as that check's warning. It is the warning of the claims check (a639fdcf623e509b6). Move line 234 below line 235. The agent id on line 234 was not verified.

### Index line
Agrees with the synthesis (lines 7-11).

### Notes for the planner (not defects in the edits' claims)
- Line 191: if the dedicated profile is the only connected browser, other Claude in Chrome work on Keshav's signed-in profile (for example sage research agents) loses the browser. The synthesis does not state this cost.
- Line 69: the linked hiring.cafe report (ChatGPT app server, not the Claude connector) also says heavy automated use is not supported and that tool responses leave out employer apply URLs. Spike 3 should expect discovery only.
