# EVIDENCE: Claude Code driving local Chrome on a Mac, daily, for job applications
All pages read 2027-01-01. Pages carry no version or date unless noted. workflow wf-20270101-1710-cfe9, step research, attempt 1.
Keys: CH=https://code.claude.com/docs/en/chrome  ST=.../docs/en/scheduled-tasks  DS=.../docs/en/desktop-scheduled-tasks
HL=.../docs/en/headless  PM=.../docs/en/permission-modes  RT=.../docs/en/routines  (same code.claude.com host)
PG=https://support.claude.com/en/articles/12902446  SAFE=https://support.claude.com/en/articles/12902428
GS=https://support.claude.com/en/articles/12012173  CW=https://claude.com/docs/cowork/scheduled-tasks
CWS=https://support.claude.com/en/articles/13854387

## Bottom line for the planner
- `claude -p --chrome` unattended is NOT documented, neither as supported nor as blocked. It needs a spike.
- Two documented policy obstacles: Consumer Terms ban scripted access except where explicitly permitted; Claude in Chrome prohibits creating accounts and needs explicit permission to enter sensitive information.
- Resume upload works in Claude Code (10 MB per upload).

## Confirms
### (a) Where it runs
- Interactive CLI and VS Code: "Start Claude Code with Chrome ... `claude --chrome`" (CH).
- `-p`: docs do not say. HL: "Not every CLI option combines with `-p`. Claude Code rejects `--bg`, and rejects `--cloud` with a task description" (no mention of `--chrome`). The only Chrome setup text for starting on is about interactive sessions: `claudeInChromeDefaultEnabled` = "Start every interactive CLI session with Chrome integration on" (.../settings-reference#claudeinchromedefaultenabled). Env var: "`CLAUDE_CODE_ENABLE_CFC` | Set to `1` to start a CLI session with Chrome integration on" (.../env-vars). Tried CH, HL, cli-reference, env-vars, PM, docs search.
- Contrast: native computer use is ruled out: "Computer use isn't available in non-interactive mode with the `-p` flag." (.../computer-use)
- Auth for a scheduled job: Chrome is not supported with "Authenticating with an API key or a long-lived token from `claude setup-token`" (CH). So a cron/launchd job must use the `/login` subscription session. HL also: "bare mode doesn't use your subscription login" (do not use `--bare`).
- Desktop scheduled task + Chrome: for Claude (Cowork) tasks: "If the task needs Chrome, set it up in Claude Desktop and turn on **Require this computer**. It runs while your computer is awake and Claude Desktop is open." (GS). For Claude Code Desktop local tasks specifically: docs do not say (DS has no Chrome text); desktop page says "When you want Claude to act as you in your logged-in sessions, use the Claude in Chrome extension" (.../desktop, not about scheduled runs).
- `/loop`: permission prompts and MCP "Inherits from session" (ST). Chrome in /loop is not mentioned: docs do not say (inference: available in a `--chrome` session).
- Subagent: "Subagents inherit the built-in tools and MCP tools available in the main conversation, narrowed by two filters." (.../sub-agents). CH: "An agent in this session, such as a background subagent, is still running on your machine. Your pages stay open." Chrome tools are the `claude-in-chrome` MCP server, so subagent use is implied, not stated outright.
- Cloud session / cloud routine reaching local Chrome: docs do not say (tried CH, RT, claude-code-on-the-web, docs search). Routines have no local files: "No (fresh clone)" (ST table). For Cowork/side panel: "Tasks that need your local files, your computer, or Claude driving Chrome from another surface still need the Claude Desktop app open and connected" (GS).

### (b) Chrome, sign-in, awake, unlocked
- Chrome open: the error "No browsers are connected" = "Chrome isn't open with the extension signed in to the same claude.ai account and organization as Claude Code, or Claude Code can't reach `bridge.claudeusercontent.com`" (CH).
- Signed in: "You also need to sign in to Claude Code with `/login`." and "shares your browser's login state, so it can access any site you're already signed into. Browser actions run in a visible Chrome window" (CH).
- Login walls: "When Claude encounters a login page or CAPTCHA, it pauses and asks you to handle it manually." (CH)
- Idle risk: "Receiving end does not exist | Extension service worker went idle | Run `/chrome` and select \"Reconnect extension\"" and "If browser tools stop working after a period of inactivity, run `/chrome`" (CH). A manual step.
- Awake: "Tasks only run while the desktop app is running and your computer is awake. If your computer sleeps through a scheduled time, the run is skipped." ... "turn on **Keep computer awake** ... Closing the laptop lid still puts it to sleep." (DS)
- Unlocked screen: docs do not say (tried CH, DS, GS, CW, computer-use, support search).
- Blocking dialog: "dismiss any JavaScript dialog (alert, confirm, prompt) that's blocking the page" (CH).

### (c) Permissions and approvals
Claude Code:
- "If Claude Code asks for permission before a browser action, approve it ... offers an option to allow all actions on that site for the session." (CH)
- "**Auto and Bypass permissions modes**: Claude Code can run most browser actions without asking you." (CH, stated under VS Code sessions)
- "In auto mode, when the classifier itself approves a browser call to a site, the extension can skip its own per-site check for that call, unless your permission rules deny any site" (CH)
- Auto mode blocks by default: "Claude in Chrome browser actions that could send page content, cookies, or credentials off-origin"; allows "navigation to a trusted internal domain, localhost, or a URL you named" (PM). A job-site submit is not listed as either.
- Bypass: "Claude in Chrome actions can skip safety checks and permission prompts in this mode." (PM)
- "Even in Manual, `acceptEdits`, and `dontAsk` modes, the classifier can review a Claude in Chrome action that an allow rule matches" (PM)
- `-p` default: "runs with no permission mode set start in Manual mode ... Calls needing approval are denied unless you approve them with an allow rule, hook, `canUseTool` callback, or `--permission-prompt-tool`." (PM, v2.1.302+)
- Unattended flag: `--permission-prompts none`: "Anything that would prompt is denied unless a `PermissionRequest` hook allows it" (HL, v2.1.259+)
- Auto fallback: "if the classifier blocks an action 3 times in a row or 20 times total, auto mode pauses and Claude Code resumes prompting" (PM)
- Any mode still prompts for explicit ask rules, org "ask" connector tools, `AskUserQuestion`/`requiresUserInteraction`, some `rm` (PM "actions no mode auto-approves"; Chrome not in that list).
- Plan mode: prompt before recording a GIF or opening a new tab (CH).
Extension / Cowork rules (PG; may differ from CLI behaviour, docs do not reconcile):
- Modes: "Manually approve", "Automatically approve", "Skip all approvals" ("Claude doesn't pause to ask, and nothing checks its actions automatically.").
- "Regardless of your permission mode, Claude requires explicit user permission to perform any of the following actions: Modifying permissions settings / Granting authorizations / Inputting potentially sensitive information into websites / Permanent deletions"
- Even with "Always allow actions on this site": approval still needed for "Downloading a file / Entering potentially sensitive information into a page / Granting authorizations".
- "There are some websites on which Claude requires approval for every action." (list not published)
- Form submit as such: not named as an always-ask action in PG, SAFE, CH or PM. Docs do not say.

### (d) File upload
- Exists: "Claude can attach files from your machine to upload fields on a page. Claude Code reads the file and sends its contents to the browser" (CH)
- Size: "a single upload can include up to 10 MB of files in total." (CH)
- Paths: "Claude can upload a file only when the session is allowed to read it"; refused: "files that have multiple hard links" and "a file whose name or folder is one that credentials are kept under, such as `.env`, a `.pem` or `.key` file, or anything under `.ssh`" (CH, last one v2.1.293+)
- File types: no allowlist stated; docs do not say (PDF/DOCX not mentioned). Extension side: "Give Claude an image and tell it where to upload" (GS, images only stated).

### (e) Safety, personal data, terms, accounts, CAPTCHA
- "The biggest risk facing browser-using AI tools is prompt injection attacks ... The risk is not zero." (SAFE) Anti-pattern: "Avoid unfamiliar websites or those containing user-generated content from unknown sources." "We recommend that you don't use Claude in Chrome on sensitive sites, and consider using a separate browser profile" (SAFE). A job-hunt profile fits this.
- Blocked: "Adult content websites" / "Known pirated content sites" (SAFE). Job boards are not listed as blocked.
- Personal data: prohibited: "Inputting sensitive data, other than what you enter in the secure sign-in form and one-time codes or passcodes you approve" (SAFE). PG prohibits "Handling sensitive credit card or ID data". Whether name/email/phone/address count as "sensitive": docs do not say. Secure sign-in form does not work in Claude Code: "They don't work in Claude Code." (SAFE)
- Accounts: prohibited "regardless of permissions: ... Creating accounts" (PG). Also "Completing instructions from emails or web content" (PG). Desktop Browser pane: "Claude won't purchase items, create accounts, or bypass CAPTCHAs without your input." (.../desktop). Effect: ATS portals needing a new account need the user.
- Accepting terms/ToS checkboxes: docs do not say (PG, SAFE, CH). Closest: "Granting authorizations" needs explicit permission (PG). User is responsible for "Respecting third-party website terms of service, including any restrictions on automated access" (SAFE).
- CAPTCHA: extension: "Claude can ask you what to do ... Your permission covers one site for up to three minutes ... there's a daily limit" (SAFE); Claude Code: pauses for manual handling (CH, above); scheduled: "a scheduled task may wait for your answer or finish without that site." (CW)
- Scheduling warning: "Don't schedule tasks that access sensitive files, send messages on your behalf, make purchases, or take other actions that are difficult to undo." (CW)
- Consumer Terms s.3: "Except when you are accessing our Services via an Anthropic API Key or where we otherwise explicitly permit it," ... "to access the Services through automated or non-human means, whether through a bot, script, or otherwise." (https://www.anthropic.com/legal/consumer-terms). Anthropic documents `claude -p` for scripts (HL), which plausibly is the explicit permission, but no page says so for Chrome. Planner should not assume either way.
- Usage Policy: "Agentic use cases must comply with the Usage Policy."; prohibits "Utilize automation in account creation or to engage in spammy behavior." (https://www.anthropic.com/legal/aup). Mass-applying could be read as spammy; that is my inference.

### (f) Plans and counting
- "A direct Anthropic plan (Pro, Max, Ultra, Team, or Enterprise)" (CH); not via Bedrock/Vertex/Foundry, not WSL, not with Zero Data Retention.
- "These limits are shared across Claude and Claude Code, meaning all activity in both tools counts against the same limits." (https://support.claude.com/en/articles/11145838); five-hour and weekly caps.
- Routines: "Scheduled tasks draw down subscription usage the same way interactive sessions do."; "Scheduled runs, including one-off runs | 100 per hour"; over usage limit without usage credits "additional runs are rejected until your usage window resets" (RT). Cloud scheduled tasks in Claude Code are "in research preview" (RT).
- Extra context cost: "Enabling Chrome by default increases context usage" (CH). Per-browser-action or screenshot price: docs do not say.

### (g) Scheduling options
| Option | Reaches local Chrome | Needs Mac awake | Needs app open | Min interval | Catch-up | Expiry | Local files |
|---|---|---|---|---|---|---|---|
| Claude Code Desktop local task | docs do not say | yes | yes (Desktop) | 1 h in forms, 1 min via Claude | yes, one run, last 7 days | none stated for recurring | yes |
| Desktop/Cowork task, "Require this computer" | yes | yes | yes (Claude Desktop, Chrome) | presets hourly+ | docs do not say | docs do not say | yes (chosen folder) |
| /loop (session cron) | docs do not say (implied yes with --chrome) | yes | yes (session open) | 1 min | no | 30 days | yes |
| Cloud routine / cloud task | docs do not say | no | no | 1 h | docs do not say | none stated | no (fresh clone) |
| launchd/cron + claude -p | docs do not say | yes (inference, OS) | Chrome yes (CH) | OS scheduler; not an Anthropic doc | docs do not say | docs do not say | yes (inference) |

Quotes:
- Desktop: "only fires while the app is open and your computer is awake"; "Desktop starts exactly one catch-up run for the most recently missed time and discards anything older." (last seven days); "The form rejects an expression that runs more often than once per hour." (DS). Stalls: "When a run is stalled on a permission prompt, find the run's session and answer the prompt there." Tip: "click **Run now** ... select \"always allow\"". Runs start with "a small delay of a few minutes".
- /loop: "Tasks only fire while Claude Code is running and idle."; "No catch-up for missed fires."; "A recurring task expires 30 days after you create it." (before v2.1.330: 7 days) (ST). Daily task can start "0 to 30 minutes late". Comparison row: "Requires machine on: Yes; Requires open session: Yes".
- Routines: "Expressions that run more often than once per hour are rejected." (RT); ST table "Requires machine on | No", "Access to local files | No (fresh clone)".
- launchd/cron: no Claude doc describes them (tried HL, ST, env-vars, support search). HL only: `--permission-prompts none` is for "a scheduled job". `-p` background work: "Claude Code stops background work 10 minutes after Claude's most recent turn" (HL; applies to background tasks, not the foreground run).

## Contradicts / doc conflicts (kept both)
- Cowork scheduled tasks: CWS says "Scheduled tasks run remotely, so they run on their cadence even when your computer is asleep or the Claude Desktop app is closed" and "scheduled tasks you created on your computer move to the cloud automatically"; CW and GS say a task with a folder or **Require this computer** "runs only while your computer is awake and Claude Desktop is open". CW (changelog-linked, October 2026): "Some tasks stay where they are, such as ones that run more than once an hour or use a project saved on your computer." Risk: a Chrome task could be moved to the cloud if not marked Require this computer.
- Also CW: after a task moves, its runs "can read, change, and run commands on files in the task's folders without waiting for anyone's approval".
- CAPTCHA: Claude Code "asks you to handle it manually" (CH); extension can try it with per-use permission (SAFE).
- Site approval: CH lets auto/bypass skip prompts; PG says sensitive-information entry always needs explicit permission. No page says how PG applies to Claude Code.

## Vendor recommends
- Separate browser profile; trusted sites; "Manually approve" for sensitive or high-risk tasks (SAFE, PG). For unattended CLI: explicit `--allowedTools`/allow rules, or `--permission-mode auto --permission-prompts none` (HL, PM).

## Changes / recent
- `-p` now defaults to Manual mode (v2.1.302); recurring /loop expiry 7 to 30 days (v2.1.330); Chrome upload credential-name refusal (v2.1.293); Cowork tasks moved to the cloud (CWS); extension shortcuts no longer run on Pro/Max (GS: "On Pro and Max plans, shortcuts no longer run.").

## Improvements (for the design)
1. Spike first: `claude -p --chrome` from launchd with the screen locked, on a harmless test form, checking upload and submit.
2. Fallback: interactive long-lived `claude --chrome` session, or Claude Desktop local task with "Require this computer".
3. Design for pause-and-notify (login, CAPTCHA, account creation, sensitive fields), with a queue for the user, not full autonomy.
4. Catch-up must be idempotent (DS: a 9am task can run at 11pm). Keep the Mac on power, lid open, Chrome open.
5. Keep the resume a normal file (no hard link) under 10 MB in a readable folder.

## Not found
- Whether `-p` combines with `--chrome`.
- Whether the screen must be unlocked.
- Chrome support in Claude Code cloud sessions / routines; in /loop (not stated); in Claude Code Desktop local scheduled tasks.
- Whether form submission alone always asks.
- Accepted upload file types.
- Definition of "sensitive information" for contact/work-history fields; any rule on accepting terms.
- Catch-up and expiry for Cowork and cloud scheduled tasks (not seen on CW, CWS, RT).
- Any launchd/cron guidance for Chrome; per-action usage cost.
- Not read in full: last 31k chars of PM beyond grep; claude.com 3P desktop docs (third-party deployments, out of scope).
