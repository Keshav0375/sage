# EVIDENCE: Gmail access and application-mail classification (read 2027-01-01, wf-20270101-1710-cfe9 research.mail/1)

Nothing was executed against any mailbox. "Schema" = tool definition read in this session (no public link).
Doc pages carry no version or last-updated date unless noted.

## Links
- [C1] https://claude.com/docs/connectors/google/gmail
- [C2] https://support.claude.com/en/articles/10166901-use-google-workspace-connectors
- [CC1] https://code.claude.com/docs/en/mcp
- [CC2] https://code.claude.com/docs/en/headless
- [CC3] https://code.claude.com/docs/en/routines
- [K1] https://docs.composio.dev/toolkits/gmail
- [K2] https://docs.composio.dev/docs/triggers
- [K3] https://docs.composio.dev/docs/setting-up-triggers/troubleshooting
- [K4] https://docs.composio.dev/docs/agent-setup/unattended-authentication (updated 2026-12-16)
- [K5] https://docs.composio.dev/docs/composio-connect
- [K6] https://composio.dev/pricing
- [K7] https://docs.composio.dev/reference/rate-limits (API v3.1, updated 2026-12-15)
- [G1] https://developers.google.com/workspace/gmail/api/reference/quota

## Comparison
| Row | claude.ai Gmail connector | Composio Gmail toolkit |
|---|---|---|
| search | Yes: "search your email" [C1]; schema `search_threads`, Gmail query syntax, max 50 per page. "Some advanced Gmail filters may not be supported" [C2] | Yes: `GMAIL_FETCH_EMAILS`, Gmail query, max 500 per page (schema; [K1]) |
| create label | Yes: schema `create_label`, nested `a/b`. Docs only say "Manage email organization" with labels [C2] | Yes: `GMAIL_CREATE_LABEL`, nested; 409 if the name exists (schema; [K1]) |
| add label | Yes: "label email" [C1]; `label_message` / `label_thread` take label IDs (schema) | Yes: `GMAIL_ADD_LABEL_TO_EMAIL`, `GMAIL_MODIFY_THREAD_LABELS`, `GMAIL_BATCH_MODIFY_MESSAGES` up to 1,000 (schema; [K1]) |
| send | Any recipient (to/cc/bcc), plus drafts, reply, forward: "draft, send, reply to, forward" [C1]. Approval by default outside Auto mode [C2]; in Auto it "can send and change email without asking" [C1] | Any recipient, plus drafts: `GMAIL_SEND_EMAIL` ("me" = self), `GMAIL_SEND_DRAFT` (schema; [K1]) |
| trigger on new mail | unknown (tried: [C1], [C2], connector tool list, [CC3]). Routines fire on schedule, API or GitHub events, no Gmail event [CC3] | Yes: `GMAIL_NEW_GMAIL_MESSAGE` (also `GMAIL_EMAIL_SENT_TRIGGER`) [K1]; delivered to your webhook URL [K2] |
| unattended | Yes, with conditions. `claude -p`: connectors load only with a claude.ai subscription login, not with `ANTHROPIC_API_KEY` or a `claude setup-token` token [CC1]; tools need `--allowedTools` / allow rules [CC2]. `--bare` skips MCP and the claude.ai login [CC2]. Cloud routines include connectors, run in auto mode, may still stop on a prompt; minimum 1 h [CC3] (research preview) | Yes: API key without a browser [K4]; MCP at connect.composio.dev with `x-consumer-api-key` header [K5]. Google consent is a one-time browser step [K5] |

## Facts with quotes
Connector
- All plans: "available on every Claude plan: Free, Pro, Max, Ultra, Team, and Enterprise" [C1]. No separate connector price or mail-specific quota stated.
- Approval: "By default, outside Auto mode, Claude asks for your approval before each of these actions." [C2] For scheduled tasks: "If you select Allow for all scheduled runs ... later runs can use that tool without asking." [C1]
- Claude Code: "Connectors from claude.ai are fetched only when your active authentication method is a claude.ai subscription login." [CC1]
- Routines: "Expressions that run more often than once per hour are rejected." Up to 100 scheduled runs per hour per account; runs count against subscription usage; Pro, Max, Ultra, Team, Enterprise; "research preview" [CC3].
- Bare mode: "--bare ... will become the default for -p in a future release" [CC2]. A future change that would drop connectors from a plain `claude -p` job.
- Attachments up to "about 12 MB each" [C2].

Composio
- Price: Free $0, "10,000 tool calls / month"; Standard $18 per seat per month "Coming soon", then "$0.001 per call" [K6]. Trigger count limits: not stated there.
- API rate limit per org per minute: "Hobby 2,000", "Pro 10,000" [K7]. CONFLICT: plan names differ from [K6] (Free/Standard), both read 2027-01-01. Shared managed app also has its own 429 limit (code 7800) [K7].
- Trigger speed: "Gmail triggers use webhooks on Composio-managed auth, so events arrive in seconds" [K1]; polls if created as a polling trigger, or on own OAuth app without Pub/Sub webhook [K1].
- Poll interval: "polling_interval, 2 minutes by default" [K3]; [K2] same. CONFLICT: a Composio preview-deployment page (undated, not the live docs) says 15-minute minimum on managed auth: https://docs-1lmfbihiu.preview.composio.dev/docs/troubleshooting/triggers . [K1] still lists both triggers with "Type: poll" in the reference section while its FAQ says webhooks.
- Polling baseline: "Messages that existed before that baseline are not a backfill." [K3] A daily sweep is still needed for history.
- ASSUMPTION: a trigger needs a reachable webhook endpoint (or an SDK subscriber) to wake Claude Code; no doc read shows a trigger starting Claude Code directly.

Gmail API underneath [G1]
- 6,000 quota units per user per minute per project; 1,200,000 per project. messages.list 5, messages.get 20 (60 full), messages.modify 5, send 100.
- Standard tier never charged; Scaled tier charges start April 1, 2027 above daily allowances (10M+ requests). Irrelevant at one user.

## Classification and matching (projects)
1. Haolinc/job-tracker https://github.com/Haolinc/job-tracker
   - Classify: "a fast parser handles the common job boards; a local AI (Ollama) handles the rest" (qwen2.5:7b). Skips already-processed message ids.
   - Match (code read: server/services/applicationMatcher.ts): candidates by sender company domain (job-board hosts excluded) UNION company name; then requisition number; then normalised role title (exact, else substring only if exactly one); status mail only joins an application dated on or before it; apply confirmations paired within 4 days.
2. harshrc1357/job-tracker https://github.com/harshrc1357/job-tracker
   - Classify: pre-filter, then LLM (Gemini, GPT fallback). Classes: Applied, Screening, Assessment, Interview, Offer, Rejection, Reminder, Staffing/recruiter, Verification.
   - Match: "Thread -> Employer + Role -> Employer -> ask"; unsure goes to a review queue.
   - Rules in docs/linking-scenarios.md (https://github.com/harshrc1357/job-tracker/blob/main/docs/linking-scenarios.md): ATS sender (icims/greenhouse/lever/workday/ashby/smartrecruiters) means employer comes from display name, subject or body; rejection with no role and several open applications = ask, never auto-close; stage never moves backwards; OTP and job-alert mail never create an application; requisition ID is "present in ~1% of bodies" (author's claim, no data shown; so do not rely on it).
3. johnson00111/gmail_job_app_tracker https://github.com/johnson00111/gmail_job_app_tracker
   - Filter (config.py): Gmail query of keywords OR `from:(greenhouse OR lever OR workday OR ashby OR smartrecruiters OR hackerrank OR indeed OR breezy)`, minus subjects "job alert", "security code", "password", "verify", "account", "newsletter".
   - Classify: qwen2.5-coder:7b, 13 types (e.g. application_confirm, rejection, interview_invite, offer, action_needed). Matching method not documented.
4. n8n template 15299 https://n8n.io/workflows/15299-automatic-workflow-to-categorise-your-job-status/
   - Regex spam filter, then Llama 3.1 8B extracts company, role, status (applied/rejected/interview/offer); any "unfortunately" forces rejected (crude). Company fallback: sender display name, sender domain (generic domains blocked), body phrases; second LLM pass judges.
5. VivekMalipatel23 DeBERTa zero-shot/NLI model: Applied, Rejected, Irrelevant, Accepted; no metrics given. https://huggingface.co/VivekMalipatel23/applicationTracker_DeBERTa_v3_base_finetuned

Accuracy: only one figure found. yadava5/jobtracker-setfit-classifier, "macro-F1 0.979 on the committed v3 evaluation set", self-reported, 8 classes (applied, assessment, follow_up, interview, offer, other, pending_application, rejection). Seen only in a web-search summary; the page returned HTTP 401 on 2027-01-01, so UNVERIFIED. Do not use it in a decision. https://huggingface.co/yadava5/jobtracker-setfit-classifier

Not seen in any source: plus-addressing used for matching.

## Improvements (for the design)
- Daily scheduled sweep with a Gmail query plus processed-id store covers the ask; a trigger adds a public endpoint for little gain.
- Match order: thread id, then company (display name/body for ATS senders, domain otherwise) + role, else ask. Never auto-close on ambiguity; never move a stage backwards.
- Let the application log created at apply time be the source the mail is matched against.
- Unattended Claude Code with the connector: keep subscription login, avoid `--bare`, allow only search/get/label tools (send only if the "applied" mail needs it).

## Not found
- A Gmail new-mail trigger for the claude.ai connector.
- Connector-specific rate limits or send caps.
- Composio trigger count limits and a documented minimum polling interval on the live docs.
- Composio price for trigger events.
- Any independently verified accuracy figure for application-mail classification.
- A project that matches by plus-address.
- Whether routine auto mode reliably allows connector send/label without a prompt (docs say it may stop).
- Gmail account daily send limit (not researched; one notification mail per application is the only sending).
