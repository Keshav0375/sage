# EVIDENCE: auto-apply on LinkedIn Easy Apply, Indeed Apply, hiring.cafe
Step research-terms, attempt 1. All pages read 2027-01-01. Read-only; no account used, no form touched.

## Table
| Platform | Account | CAPTCHA or code | Upload | Questions | Public submit API | Application limits |
|---|---|---|---|---|---|---|
| LinkedIn Easy Apply | Yes, signed in ([help a512388](https://www.linkedin.com/help/linkedin/answer/a512388)). Conflict: [a510363](https://www.linkedin.com/help/linkedin/answer/a510363/upload-your-resume-to-linkedin) mentions applying while not logged in | No official page found on CAPTCHA at apply (read a512388, a8068422). Bot repos report `/checkpoint/challenge/` "security check" and stop for the human (practitioner, [example](https://github.com/NathanDuma/LinkedIn-Easy-Apply-Bot/blob/master/linkedineasyapply.py), undated). Official: account verification can raise a lowered limit ([a8068422](https://www.linkedin.com/help/linkedin/answer/a8068422?lang=en)) | Word or PDF, under 2MB recommended; 4 recent resumes kept ([a510363](https://www.linkedin.com/help/linkedin/answer/a510363/upload-your-resume-to-linkedin)). Saved answers can be pre-filled ([a512348](https://www.linkedin.com/help/linkedin/answer/a512348?lang=en)). Parsing of the uploaded file: not found | Required fields plus employer questions, supplied through the ATS integration ([Apply Connect](https://learn.microsoft.com/en-us/linkedin/talent/apply-connect/apply-connect-overview), 2026-09-09). No public GET of a job's questions found | No candidate API found. Apply Connect is for LinkedIn ATS partners who receive applications ([doc](https://learn.microsoft.com/en-us/linkedin/talent/apply-connect/apply-connect-overview)) | Daily cap (number unpublished), resets end of day UTC; rapid submits pause Easy Apply; cap may be lowered for inauthentic activity ([a8068422](https://www.linkedin.com/help/linkedin/answer/a8068422?lang=en)) |
| Indeed Apply | Yes, "Create an account or sign in" ([support](https://support.indeed.com/hc/en-us/articles/204652920-Applying-for-a-Job-on-Indeed)). Partner data doc also describes signed-out applicants verified by one-time password ([application data](https://docs.indeed.com/indeed-apply/application-data)) | Phone verification "in some cases" ([support](https://support.indeed.com/hc/en-us/articles/204652920-Applying-for-a-Job-on-Indeed)); email or phone verification may be required ([Terms A.3.5](https://www.indeed.com/legal)); optional post-apply "bot mitigation check" (support). CAPTCHA / Cloudflare challenge / login wall on driven browsers (practitioner, [jobpilot #1246](https://github.com/maazbin/jobpilot/issues/1246), late 2026) | Indeed profile or file ([support](https://support.indeed.com/hc/en-us/articles/204652920-Applying-for-a-Job-on-Indeed)); pdf, doc, docx, rtf, txt ([partner object](https://docs.indeed.com/api/job/objects/SourcedJobPostingIndeedApplyInput)). Question attachments 5 MB each, 15 MB per application including resume ([screener ref](https://docs.indeed.com/indeed-apply/screener-questions)). Resume-only size limit and parse/autofill: not found (read support apply article, cover-letter article, partner docs) | Employer screener questions (text, textarea, select, multiselect, date, file), US-only demographic questions, cover letter up to 4,000 characters when required ([screener ref](https://docs.indeed.com/indeed-apply/screener-questions), [cover letters](https://support.indeed.com/hc/en-us/articles/32096856897933-Apply-Adding-or-Uploading-Cover-Letters)). Questions JSON is hosted by the employer/ATS at its own URL; no public Indeed GET found | No candidate API. Indeed Apply API is for employers/ATS partners with an `apiToken` and shared secret; Indeed POSTs applications to them ([guide](https://docs.indeed.com/indeed-apply/direct-employer)) | Daily cap possible, shown when reached; number unpublished ([guidelines](https://www.indeed.com/help/job-seekers/articles/360028540531-indeed-job-seeker-guidelines), [Terms A.3.5](https://www.indeed.com/legal)) |
| hiring.cafe | Not for search; account optional for saved searches, boards, resume ([about](https://hiringcafe.com/about), [connector](https://hiringcafe.com/documentation/hiringcafe-claude-connector)). Applying happens on the employer's site, which has its own rules | None documented for hiring.cafe itself. Cloudflare 403 met by WebFetch on the connector doc page (this session); employer ATS checks apply at submit (below) | Resume can be put on a HiringCafe profile / Talent Network ([privacy](https://hiringcafe.com/private-policy), 2026-11-13). Types, size, parsing: unknown (read terms, privacy, about, documentation index). The employer form takes the application upload | None of its own for applying; the employer ATS asks them ([connector](https://hiringcafe.com/documentation/hiringcafe-claude-connector): links "to the employer's own application page") | None. MCP connector is read-only: "nothing it does can ... submit an application" ([connector](https://hiringcafe.com/documentation/hiringcafe-claude-connector)) | None found in terms or privacy policy |

## Terms, word for word
### LinkedIn
User Agreement, "Effective on November 3, 2025", https://www.linkedin.com/legal/user-agreement, section 8.2 "You agree that you will not":
- 2: "Develop, support or use software, devices, scripts, robots or any other means or processes (such as crawlers, browser plugins and add-ons or any other technology) to scrape or copy the Services, including profiles and other data from the Services;"
- 3: "Override any security feature or bypass or circumvent any access controls or use limits of the Services (such as search results, profiles, or videos);"
- 13: "Use bots or other unauthorized automated methods to access the Services, add or download contacts, send or redirect messages, create, comment on, like, share, or re-share posts, or otherwise drive inauthentic engagement;"

Help page "Prohibited software and extensions", "Last updated: 4 weeks ago" (relative date), https://www.linkedin.com/help/linkedin/answer/a1341387?lang=en:
- "we don't permit the use of unauthorized third party software, including \"crawlers\", bots, browser plug-ins/extensions, or AI agents that copy data, modify the appearance of, or automate activity on LinkedIn's website."
- "Using approved third-party software, including official APIs and authorized agentic tools, is permitted as long as the usage adheres to LinkedIn's terms and policies."
- Listed feature of a prohibited tool: "Performing actions on LinkedIn automatically or via your interaction with the tool."

Reading: "AI agents that ... automate activity" covers a Claude-in-Chrome apply run.

### Indeed
Terms of Service, "Last Updated: December 30, 2026", https://www.indeed.com/legal
- A.3.5: "Use of any automation, scripting, or bots to automate the Indeed Apply process outside of Indeed's official vendors and tooling is prohibited."
- A.21 DO NOT: "Use any automated system (bots, scrapers, spiders, AI or Agentic AI) to access, data-mine, or submit content to the Site, in bulk or otherwise, without Indeed's express written permission (we conditionally grant permission to crawl the Site solely as outlined in our robots.txt file)."
- A.21: "Submit job applications or other User Content by automated means, in bulk or otherwise, other than by automated tools that the Site explicitly offers or that have been otherwise agreed to in writing with Indeed;"
- Guidelines: "Don't use third-party bots or other automated tools to apply for jobs." (https://www.indeed.com/help/job-seekers/articles/360028540531-indeed-job-seeker-guidelines)
- A separate clause mentions a "Permitted AI Connector" for third-party AI platforms that Indeed may offer; general bot bans "remain in full effect".

### hiring.cafe
Terms, "Effective Date: Aug 28, 2024 Last updated: Oct 27, 2026", https://hiringcafe.com/terms-and-conditions
- "You agree to use the website only for lawful purposes and in a way that does not infringe the rights of, restrict or inhibit anyone else's use and enjoyment of the website."
- "You must not: Republish material from HiringCafe; Sell, rent, or sub-license material from HiringCafe; Reproduce, duplicate, or copy material from HiringCafe; Redistribute content from HiringCafe" (list joined with semicolons)
- No clause naming bots, scraping or automation in the text read.

robots.txt (https://hiringcafe.com/robots.txt; hiring.cafe redirects there), `User-agent: *`:
- Allow: `/$`, `/about`, `/work-here`, `/careers`, `/job`, `/jobs`, `/ai-search/$`, `/recently-posted-jobs`, `/insights`, `/talent-network`, terms, privacy
- Disallow: `/cdn-cgi/`, `/viewjob/`, `/applyclick`, `/api/applyclick/`, `/api/sponsored/`, `/org/`, `/company/`, `/b/`, `/req/`, `/board/`, `/*?searchState=*`, `/*?page=*`, `/*&page=*`, `/admin/`, `/account`, `/inbox`, `/invite/`, `/applicant/`, `/share/`, `/myhiringcafe/`, `/ai-search/`
- `meta-externalagent` and `Applebot-Extended`: `Disallow: /`. Sitemaps published, incl. `jobs-sitemap.xml`, `job-posting-sitemap.xml`.

## hiring.cafe: hosting and permitted reading
- Links out. Connector doc (2026-11-13): "Claude returns matching jobs with links straight to the employer's own application page." Same doc: "Selecting View job opens that posting on HiringCafe." A third-party test (2026-10-13) says the MCP `applyUrl` is a HiringCafe URL, not the ATS URL ([report](https://moonuel.github.io/semantic-career-map/research-reports/015-hiringcafe-mcp/)) (practitioner). Conflict kept; test the connector.
- Permitted read: official no-sign-in MCP connector `https://hiringcafe.com/api/mcp`; optional read-only account scopes `saved_searches:read`, `resume:read` ([doc](https://hiringcafe.com/documentation/hiringcafe-claude-connector)). Also ChatGPT and Muse connectors ([index](https://hiringcafe.com/documentation)).
- The same third-party report quotes a limit "Heavy automated use is not supported" on the ChatGPT app and one result per company, 25 per call (practitioner, not checked against the vendor page).
- No REST API (practitioner, [jobspipe](https://jobspipe.dev/blog/hiring-cafe-api), 2026-07-28; vendor silent). RSS or email alerts: not found.

## Employer ATS (where hiring.cafe jobs get submitted)
| ATS | Candidate-page terms on automated submission | Submit API and key | Questions by public GET | Checks |
|---|---|---|---|---|
| Greenhouse | MyGreenhouse User Agreement, "Effective Date: January 29, 2025", 3(z): "use automated means, including spiders, robots, crawlers, or similar means or processes to access or use the Services." ([agreement](https://my.greenhouse.io/users/agreement)). Covers MyGreenhouse; nothing found about the no-account employer form | POST needs the employer's API key ([Job Board API](https://docs.greenhouse.io/job-board.html)) | Yes, `questions=true` on the job GET, no key (same doc). Resume: pdf, doc, docx, txt, rtf | Invisible reCAPTCHA; "In some cases, a user may be asked to submit a code from their email to verify their identity." ([support](https://support.greenhouse.io/hc/en-us/articles/115005448066)) |
| Ashby | Nothing found; read a search and a second-hand summary saying ToS (updated 2025-09-29) binds the customer ([issue](https://github.com/bgoleno/opportun/issues/113), practitioner) | `applicationForm.submit` "Requires the candidatesWrite permission." ([ref](https://developers.ashbyhq.com/reference/applicationformsubmit)) | Not checked | Spam protection that tries to detect bots (practitioner, same issue) |
| Lever | Nothing found; second-hand: ToS (2023-08-25) binds customers only ([issue](https://github.com/bgoleno/opportun/issues/113), practitioner) | POST needs the employer's key ([postings-api](https://github.com/lever/postings-api)) | No: docs say it does not "Expose custom questions built into your job postings." | reCAPTCHA / hCaptcha (practitioner, same issue) |
| Workday | Candidate career-site terms not found. Second-hand: workday.com Online Terms (2026-08-13) bar apps that interact with "our Sites" without consent; scope over tenant career sites unchecked ([issue](https://github.com/bgoleno/opportun/issues/113), practitioner) | Not checked | Not checked | Not checked |
| SmartRecruiters | Candidate Terms, "Last modified on 14th May 2019": "Use automatic means to access content or data from other users;" ([terms](https://www.smartrecruiters.com/legal/terms-of-use/)). No clause on automated submission seen | Not checked | Not checked | Not checked |

## Improvements
- Do not auto-submit on LinkedIn or Indeed: both ban it by name and risk the account. Have the agent prepare answers and let the user submit, or skip those routes.
- Submit on employer ATS forms; stop and hand to the user on any CAPTCHA or email code (a Gmail-reading step for the Greenhouse code is a design decision, not covered by these sources).
- Read questions ahead with Greenhouse `questions=true`; read hiring.cafe through its MCP connector, not by scraping.

## Not found
- LinkedIn daily cap number; official CAPTCHA description at apply; resume parsing of an Easy Apply upload; a public GET of job questions.
- Indeed daily cap number; resume size limit; parse/autofill behaviour; official description of a CAPTCHA during apply. Terms read by targeted excerpts, not all 351k characters.
- hiring.cafe resume types/size/parsing; RSS or email alerts; REST API; any automation clause in its terms.
- Ashby, Lever, Workday candidate-page terms (primary text not read); Ashby/Workday/SmartRecruiters question GETs.
- Reddit: not read (server needs API credentials since 2026-11-13).
