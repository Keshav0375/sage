# A5: real public datasets for the FinAdvisor corpus (round r5b)

workflow: wf-20261213-1421-3a8e  step: research-aws  attempt: 1
Read date for every item: 2026-12-13 unless marked otherwise. "snippet" = licence/size read from the Exa search result for that page, not from a full fetch. "UNVERIFIED" = not confirmed on an official page.
Reuse: licences for FinanceBench, FinQA, TAT-QA, ConvFinQA, FinDER, DocFinQA, ObliQA, SEC EDGAR, N-1A, FINRA, eCFR, EUR-Lex, ESMA, FCA Handbook, legislation.gov.uk are taken from r4 (A-eval-sets.md, A-us-sources.md, A-eu-uk-sources.md, read 2026-11-01/02). Not re-checked here unless noted.

## 1. Table: datasets and sources

Columns: name | URL | licence (exact) | public-repo redistribution | size | jurisdiction | Q&A seeds | format.

### 1a. New in this round (Kaggle and Hugging Face)

| # | Name | URL | Licence (exact) | Public-repo redistribution | Size | Jurisdiction | Q&A seeds | Format |
|---|---|---|---|---|---|---|---|---|
| K1 | SEC 10-K/10-Q Risk Factors and MD&A Text (CyberMax) | https://www.kaggle.com/datasets/cybermaxtools/riskroll-sec-10k-10q-sections | "CC0: Public Domain" (snippet) | yes (CC0) | 5,245 sections, 2,098 filings, ~20.4M words; filings 2026-02 to 2026-09 only | US | 0 | parquet by filing month |
| K2 | SEC Edgar Annual Financial Filings 2021 (pranjalverma08) | https://www.kaggle.com/datasets/pranjalverma08/sec-edgar-annual-financial-filings-2021 | "CC0: Public Domain" (snippet) | yes (CC0) | not shown | US | 0 | CSV/text (not verified) |
| K3 | SEC EDGAR 10-K/10-Q line items 2008-2023 (jamesglang) | https://www.kaggle.com/datasets/jamesglang/sec-edgar-company-facts-september2023 | "CC0: Public Domain" (snippet) | yes (CC0) | companyfacts.csv 13.86 GB | US | 0 | CSV (XBRL numbers, no text) |
| K4 | S&P 500 SEC 10-K: Financials and NLP Sentiment (yash2072005) | https://www.kaggle.com/datasets/yash2072005/s-and-p-500-sec-10-k-financials-and-nlp-sentiment | "CC0: Public Domain" (snippet) | yes (CC0) | 1,487 rows x 9 cols (derived metrics, no filing text) | US | 0 | CSV; updated 9 months before 2026-12-13 |
| K5 | Companies data (toobasohail134), 10-K Item 7 and 7A from sec-api.io | https://www.kaggle.com/datasets/toobasohail134/companies-data | "Unknown" (page shows Unknown) | NO until licence is known | 5,495 files, 303 companies, 2003-2022; 496 MB | US | 0 | text files |
| K6 | ETFIQ US ETF Data | https://www.kaggle.com/datasets/etfiqdata/etfiq-us-etf-data | Kaggle: "Other (specified in description)". Publisher licence page https://etfiq.com/license/ (last updated 2026-12-12, fetched): ETFIQ-computed numbers free with attribution; issuer-published data "stays under its owner's terms" | store-link-only for issuer fields; ETFIQ-computed fields OK with attribution | 5,071 ETFs, 431 buffer ETFs, ~15 MB JSON | US | 0 | JSON (screener, promise-index, scores, funds, flows) |
| K7 | Mutual funds and ETFs (stefanoleone992), Yahoo Finance | https://www.kaggle.com/datasets/stefanoleone992/mutual-funds-and-etfs | "CC0: Public Domain" (snippet) | CC0 on the file, but the source is Yahoo Finance scraping (Yahoo terms not read) | 23,783 MF + 2,310 ETF; values Nov 2021 | US | 0 | CSV. FLAG: stale (2021 values) and scraped source |
| K8 | Full holdings top 100 ETFs (jackstev298), scraped from Schwab | https://www.kaggle.com/datasets/jackstev298/full-holdings-data-for-the-top-100-etfs | "CC BY-SA 4.0" (snippet) | yes with share-alike; Schwab source terms not read | not shown | US | 0 | CSV. Low fit for RAG |
| K9 | HoldingsIntel Smart Money (13F) | https://www.kaggle.com/datasets/holdingsintel/smart-money-sec-filings | "Attribution 4.0 International (CC BY 4.0)" (snippet) | yes with attribution | 11.6 MB fund_top_holdings; quarterly to 2026-Q3 | US | 0 | CSV. Low fit (no filing text) |
| K10 | Financial PhraseBank, Kaggle copy (dattran2346) | https://www.kaggle.com/datasets/dattran2346/finacial-pharse-bank | "Unknown" (page). Original README: academic use; commercial needs a licence from authors | NO | 4,846 sentences; 2.0 MB | global news (English) | 4,846 labelled (sentiment, not QA) | TXT "@"-separated. FLAG |
| H1 | takala/financial_phrasebank (HF, original release) | https://huggingface.co/datasets/takala/financial_phrasebank | cc-by-nc-sa-3.0 (HF card, read) | NO (non-commercial, share-alike) | 4,846 sentences | English news | 4,846 labelled | parquet/HF. FLAG |
| H2 | virattt/financial-qa-10K (HF) | https://huggingface.co/datasets/virattt/financial-qa-10K | NOT SHOWN on card (no licence field found in the card read 2026-12-13) | UNVERIFIED: do not commit until licence is read | 7,000 rows; contexts from NVIDIA FY2023 10-K and 69 tickers (per viewer) | US | 7,000 Q/A pairs with context | HF viewer, question/answer/context/ticker/filing. FLAG |
| H3 | eloukas/edgar-corpus (HF) | https://huggingface.co/datasets/eloukas/edgar-corpus | Card text: "EDGAR data is publicly available." HF metadata in script: apache-2.0 (conflict; card has no explicit licence line in the read) | store-link-only until conflict is resolved; EDGAR text itself is public | 40.7 GB; 1993-2020; full 176,289 train rows, 22,050 val, 22,036 test; 6.5B tokens (paper) | US | 0 | HF dataset script (no longer supported by viewer); 22 section fields per filing. STALE (data to 2020; last commit "over 3 years ago") |
| H4 | PleIAs/SEC (HF) | https://huggingface.co/datasets/PleIAs/SEC | metadata "cc0-1.0", BUT card says "This dataset is presented and maintained by Pleias. All rights reserved." (conflict) | NO until resolved | 245,211 filings, 1993-2024; 7.2B words; 21.2 GB parquet | US | 0 | parquet (filename, id, year, cik, text, word_count). FLAG |
| H5 | FinBen / FinQA-type copies | see r4 A-eval-sets.md | see r4 | see r4 | see r4 | US | see r4 | see r4 |
| H6 | SEC Form 497K summary prospectuses (SEC EDGAR direct) | https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&type=497K (EDGAR archive); vendor copies: https://sec-api.io/datasets/form-497k-files (349,194 records; 3.8 GB; updated 2026-11-28) and https://secfeedapi.com/datasets/form-497k/ | SEC: "considered public information and may be copied or further distributed" (r4 A-us-sources, sec.gov privacy page, 2023-11-29). Vendor page licence not read | store-link-only for vendor dumps. Fetch from sec.gov by script (declared User-Agent, max 10 req/s) for US product docs | 349k filings since 2009; typical summary prospectus is short (ASSUMPTION: 20-60k characters) | US | 0 | HTML inside SGML; Items 2-8 fixed layout (Rule 498). Best US product-doc source |
| H7 | SCRIBE FINANCE (French fund-document QA benchmark, LREC 2026) | https://github.com/dseddah/Scribe_finance/ (paper: https://aclanthology.org/2026.fnp-1.2.pdf, published 2026-05-16) | Paper: CC-BY-NC-4.0 (ELRA proceedings). Dataset licence: NOT READ (UNVERIFIED) | UNVERIFIED; treat as NO until the repo licence is read | 1,204 expert-validated QA; 232 documents (KID/PRIIPs/prospectus) from 174 investment funds | FR (EU) | 1,204 QA (validated) | repo files not read. Strong candidate for EU product-doc evals if licence allows |
| H8 | L1nus/kiid-finance-finetune (HF) | https://huggingface.co/datasets/L1nus/kiid-finance-finetune | No licence field on card. Card note: "Rights and allowed use can vary by source/provider; verify licensing and redistribution requirements before external publication" | NO | 2,400 PRIIPs KID PDFs (312 MB PDFs) in 14 languages; sources blackrock, swissfunddata, dws, vanguard, union, fundsquare_jpmorgan, amundi, commerzreal; 2026-06-29 harvest | EU/UK-listed funds | 0 (extraction targets, not QA) | PDF + JSONL. FLAG |
| H9 | OpenKID (Fairmat) | https://openkid.eu/en/index.html | Not read | store-link-only | 220,000 KIDs claimed (vendor claim) | EU | 0 | REST API; service for distributors; terms not read. UNVERIFIED |

### 1b. From r4 (reuse, not re-checked)

| # | Name | URL (r4) | Licence (r4, exact) | Public-repo redistribution | Size | Jurisdiction | Q&A seeds | Format |
|---|---|---|---|---|---|---|---|---|
| R1 | ObliQA (RegNLP) | https://huggingface.co/datasets/RegNLP/ObliQA | apache-2.0 (API, r4 2026-11-01) | yes | 27,869 QA over 40 ADGM docs; source passages https://github.com/RegNLP/ObliQADataset | UAE (ADGM), not US/EU/UK | 27,869 (synthetic, LLM + NLI filter) | HF + GitHub |
| R2 | ObliQA-XRef | https://huggingface.co/datasets/RegNLP/ObliQA-XRef | "other" | NO until read; card says users must respect ADGM and UK PRA Rulebook terms | 17,394 rows (ADGM + UK PRA Rulebook) | UK (PRA) partly | synthetic | HF |
| R3 | FinanceBench | https://huggingface.co/datasets/PatronusAI/financebench | cc-by-nc-4.0 (HF card) | NO (link only) | 150 open of 10,231; 361 filings | US | 150 expert-checked | PDFs in GitHub repo |
| R4 | FinDER | https://huggingface.co/datasets/Linq-AI-Research/FinDER | cc-by-nc-4.0 | NO | 5,703 | US | 5,703 | HF |
| R5 | FinQA, TAT-QA, ConvFinQA, DocFinQA | per r4 | cc-by-4.0 (FinQA, TAT-QA HF); MIT (ConvFinQA, DocFinQA) | yes | 8,281; 16,552; 14,115; 7,437 | US | as listed | JSON |
| R6 | EUR-Lex consolidated texts (PRIIPs Reg 1286/2014, RTS 2017/653) | https://eur-lex.europa.eu/content/legal-notice/legal-notice.html | Consolidated texts CC BY 4.0 (attribution + changes indicated); reuse for commercial and non-commercial purposes under Decision 2011/833/EU; only OJ text is authentic | yes with attribution; label as consolidated, not authentic | PRIIPs Reg consolidated ~0.5-1.5 MB (ASSUMPTION; not measured this round) | EU | 0 | Formex/XHTML via CELLAR, no registration (r4) |
| R7 | eCFR 17 CFR 275 and 270 | https://www.ecfr.gov/api/versioner/v1 | US government work; explicit terms UNVERIFIED (r4) | yes (US gov) with caveat | Pt 275 = 223k chars; Pt 270 = 784k chars (r4 probe) | US | 0 | XML/JSON |
| R8 | legislation.gov.uk (e.g. FSMA 2000, PRIIPs-related UK SIs) | https://www.legislation.gov.uk | Open Government Licence v3.0 (r4 quote) | yes with attribution "(c) Crown and database right..." | per document | UK | 0 | XML/HTML |
| R9 | FCA Handbook (COBS 6, COBS 9A) | https://handbook.fca.org.uk/ | Handbook T&C: OGL v3.0 with "(c) FCA" credit. CONFLICT: main FCA site clause 3.3 forbids storing site content in any retrieval system without prior written permission (r4, fca.org.uk/legal, 2026-11-01) | NO until FCA permission; store-link-only | COBS size not measured (r4 gap) | UK | 0 | HTML/XML via API (revocable) |
| R10 | FINRA Rulebook | https://www.finra.org/terms-of-use | Terms forbid copying, bulk download, scraping, DB build, ML use without written permission (r4) | NO | n/a | US | 0 | DO NOT ingest |
| R11 | ESMA Q&A and FIRDS | https://www.esma.europa.eu/esma-qa-search-page | r4: ESMA copyright notice; FIRDS is instrument data | link-only for Q&A text unless the notice is confirmed | n/a | EU | Q&A list (not measured) | HTML |

## 2. Assessment of new items (what the table shows)

- Usable with no licence question: K1, K2, K3, K4 (CC0 on the Kaggle page), K9 (CC BY 4.0), R5, R1 (Apache-2.0), R6 (with attribution), R7 and R8 (government, attribution). Caveat: K1 and K2 are 2026 snapshot and 2021 data respectively; K2 is stale.
- Blocked until a licence is read: H2 (no licence on card), H4 (cc0 metadata vs "All rights reserved"), H3 (apache metadata vs card text), K5 ("Unknown"), K10 ("Unknown"), H8 (no licence; card warns), H7 (repo licence not read).
- Not redistributable: H1 and K10 (copies of Financial PhraseBank: NC-SA), R3 and R4 (NC), R2 (terms).
- Stale: K2 (2021), K7 (2021 values), H3 (2020 data), K5 (2003-2022).

## 3. Recommended corpus (3-5 sources)

Target: US, EU, UK and product docs. Chunk assumption: 512 tokens per chunk, no overlap, 1.3 tokens per English word, 4 characters per token (ASSUMPTION). Chunks = tokens / 512.

| Source | Jurisdiction / type | Commit or script? | Size assumption | Chunk estimate |
|---|---|---|---|---|
| S1. SEC 497K summary prospectuses, sample of 50 funds (fetched from sec.gov) | US product docs | SCRIPT FETCH (do not commit; SEC allows copying, but the sample should be reproducible) | 50 x 40k chars (ASSUMPTION) = 2.0M chars = ~0.5M tokens | ~1,000 chunks |
| S2. eCFR 17 CFR 275 (Investment Advisers Act rules), full part | US regulation | COMMIT (XML, ~223k chars, 1 file, US government work) | 223k chars = ~56k tokens | ~110 chunks |
| S3. EUR-Lex PRIIPs Regulation 1286/2014 + RTS 2017/653 consolidated, English | EU regulation and KID rules | COMMIT with CC BY 4.0 attribution and "consolidated, not authentic" label | ~1.0 MB (ASSUMPTION) = ~250k tokens | ~490 chunks |
| S4. FCA Handbook COBS 6 and COBS 9A (or legislation.gov.uk UK PRIIPs-related SIs) | UK regulation | SCRIPT FETCH from legislation.gov.uk under OGL v3.0. Avoid the FCA Handbook until FCA permission (R9 conflict) | ASSUMPTION 1-2 MB = ~0.25-0.5M tokens | ~500-1,000 chunks |
| S5. ObliQA questions (27,869 pairs, Apache-2.0) as eval seeds; or ObliQA source passages from GitHub | Non-US/EU/UK seeds (ADGM) | COMMIT the questions (Apache-2.0). Use only as a retrieval-check set, label as ADGM | passages ~ see r4 | Q&A seeds 27,869 |

Plus, only if licences clear: H2 financial-qa-10K (7,000 Q/A, NVIDIA 10-K contexts) as US 10-K seeds; H7 SCRIBE FINANCE (1,204 QA, FR KIDs/prospectuses) as EU product-doc seeds; K1 (CC0 10-K sections) as US 10-K text.

Chunk estimate for the whole recommended corpus (S1-S4): ~1,600 to 2,600 chunks at 512 tokens. If K1 (CC0 10-K sections) is added with 100 filings: ~2,500 more chunks (9.7k words per filing average from K1 = ~12.6k tokens = ~25 chunks per filing).

Full-corpus scale check (for reference only, not recommended): H3 EDGAR-CORPUS 6.5B tokens = ~12.7M chunks; H4 PleIAs 7.2B words = ~9.4B tokens = ~18M chunks. Too large for a demo DB; use sampling.

Sources that must be fetched by script, not committed:
- S1 (SEC 497K): SEC-hosted text, large, and the reproducible sample is the point. Declared User-Agent, <=10 req/s (r4 SEC page).
- S4 (legislation.gov.uk): fetch at build time; keep the OGL attribution string in the output.
- Any KID PDF (EU fund documents): no open licence found for issuer KIDs (DWS, iShares, Morningstar, Deutsche Bank priips repo are all UNVERIFIED on terms; r4 says treat as "ask the manufacturer"). Do not commit issuer PDFs. H8 (2,400 KID PDFs) is NOT committable.
- ETFIQ issuer fields (K6): fetch; ETFIQ-computed fields OK with attribution.

Do not commit: H1, K10, R3, R4 (NC), R10 (FINRA), R9 (FCA Handbook bulk), H2/H3/H4/H7/H8/K5 until licences are read.

## 4. Gaps and questions

- Kaggle licence values for K2, K3, K4, K7, K8, K9 come from search snippets. They were not fetched in full. Re-check the Kaggle page before committing any file.
- H2 (virattt/financial-qa-10K): licence not shown on the card read. Needs a direct read of the HF metadata or the author's repo.
- H3 and H4 conflicts: needs one more read of the HF metadata block and the author's README.
- H7 (SCRIBE FINANCE): repo licence not read. Paper is CC-BY-NC-4.0 (paper licence is not the data licence).
- EU PRIIPs size and COBS size: not measured. The chunk figures above are assumptions.
- K1 CyberMax: the free file is a snapshot of filings from 2026-02 to 2026-09 only; also a commercial upsell on the same page (no effect on the CC0 file).
- sec.gov 497K licence: "publicly available" statement from the SEC privacy page (r4). The SEC page is generic and not specific to 497K filings. Mark as ASSUMPTION for product docs.
- Yahoo Finance (K7) and Schwab (K8) scrape terms not read. Exclude unless needed.
- Questions for Keshav: none blocking. ASSUMPTION used: the corpus is a demo, not a product, and attribution lines are kept in the repo. If Keshav wants a stricter rule (no NC data and no unknown licences in the public repo), the recommended corpus above already complies.
