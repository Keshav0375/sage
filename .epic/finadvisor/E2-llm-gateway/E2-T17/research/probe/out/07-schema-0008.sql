--
-- PostgreSQL database dump
--


-- Dumped from database version 17.10 (Debian 17.10-1.pgdg12+1)
-- Dumped by pg_dump version 17.10 (Debian 17.10-1.pgdg12+1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: btree_gist; Type: EXTENSION; Schema: -; Owner: -
--

CREATE EXTENSION IF NOT EXISTS btree_gist WITH SCHEMA public;


--
-- Name: EXTENSION btree_gist; Type: COMMENT; Schema: -; Owner: 
--

COMMENT ON EXTENSION btree_gist IS 'support for indexing common datatypes in GiST';


--
-- Name: pgcrypto; Type: EXTENSION; Schema: -; Owner: -
--

CREATE EXTENSION IF NOT EXISTS pgcrypto WITH SCHEMA public;


--
-- Name: EXTENSION pgcrypto; Type: COMMENT; Schema: -; Owner: 
--

COMMENT ON EXTENSION pgcrypto IS 'cryptographic functions';


--
-- Name: vector; Type: EXTENSION; Schema: -; Owner: -
--

CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA public;


--
-- Name: EXTENSION vector; Type: COMMENT; Schema: -; Owner: 
--

COMMENT ON EXTENSION vector IS 'vector data type and ivfflat and hnsw access methods';


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: alembic_version; Type: TABLE; Schema: public; Owner: fa_owner
--

CREATE TABLE public.alembic_version (
    version_num character varying(32) NOT NULL
);

ALTER TABLE ONLY public.alembic_version FORCE ROW LEVEL SECURITY;


ALTER TABLE public.alembic_version OWNER TO fa_owner;

--
-- Name: chunks; Type: TABLE; Schema: public; Owner: fa_owner
--

CREATE TABLE public.chunks (
    tenant_id uuid NOT NULL,
    id uuid NOT NULL,
    document_id uuid NOT NULL,
    version_first_id uuid NOT NULL,
    version_last_id uuid NOT NULL,
    parent_id uuid,
    kind text NOT NULL,
    chunk_index integer NOT NULL,
    section_path text NOT NULL,
    content text NOT NULL,
    context_prefix text,
    chunk_hash text NOT NULL,
    valid_range daterange NOT NULL,
    system_range tstzrange NOT NULL,
    embed_gen smallint NOT NULL,
    embedding public.halfvec(1024),
    tsv tsvector GENERATED ALWAYS AS (to_tsvector('simple'::regconfig, ((section_path || ' '::text) || content))) STORED,
    tier_required smallint NOT NULL,
    jurisdiction text NOT NULL,
    CONSTRAINT chunks_embedding_child_only CHECK (((embedding IS NULL) OR (kind = 'child'::text))),
    CONSTRAINT chunks_kind_check CHECK ((kind = ANY (ARRAY['child'::text, 'parent'::text]))),
    CONSTRAINT chunks_tier_required_check CHECK (((tier_required >= 1) AND (tier_required <= 3)))
);

ALTER TABLE ONLY public.chunks FORCE ROW LEVEL SECURITY;


ALTER TABLE public.chunks OWNER TO fa_owner;

--
-- Name: conversations; Type: TABLE; Schema: public; Owner: fa_owner
--

CREATE TABLE public.conversations (
    tenant_id uuid NOT NULL,
    id uuid NOT NULL,
    user_id uuid NOT NULL,
    title text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);

ALTER TABLE ONLY public.conversations FORCE ROW LEVEL SECURITY;


ALTER TABLE public.conversations OWNER TO fa_owner;

--
-- Name: document_versions; Type: TABLE; Schema: public; Owner: fa_owner
--

CREATE TABLE public.document_versions (
    tenant_id uuid NOT NULL,
    version_id uuid NOT NULL,
    doc_id uuid NOT NULL,
    version_key text NOT NULL,
    valid_range daterange NOT NULL,
    system_range tstzrange NOT NULL,
    bronze_sha256 text NOT NULL,
    parser_version text NOT NULL,
    attribution_text text,
    scan_passed boolean DEFAULT false NOT NULL,
    status text NOT NULL,
    CONSTRAINT document_versions_status_check CHECK ((status = ANY (ARRAY['ingesting'::text, 'active'::text, 'superseded'::text, 'quarantined'::text, 'erased'::text])))
);

ALTER TABLE ONLY public.document_versions FORCE ROW LEVEL SECURITY;


ALTER TABLE public.document_versions OWNER TO fa_owner;

--
-- Name: documents; Type: TABLE; Schema: public; Owner: fa_owner
--

CREATE TABLE public.documents (
    tenant_id uuid NOT NULL,
    id uuid NOT NULL,
    doc_key text NOT NULL,
    source_id text NOT NULL,
    title text NOT NULL,
    doc_type text NOT NULL,
    jurisdiction text NOT NULL,
    tier_required smallint NOT NULL,
    licence_class text NOT NULL,
    source_class text NOT NULL,
    status text NOT NULL,
    CONSTRAINT documents_tier_required_check1 CHECK (((tier_required >= 1) AND (tier_required <= 3)))
);

ALTER TABLE ONLY public.documents FORCE ROW LEVEL SECURITY;


ALTER TABLE public.documents OWNER TO fa_owner;

--
-- Name: embedding_generations; Type: TABLE; Schema: public; Owner: fa_owner
--

CREATE TABLE public.embedding_generations (
    gen smallint NOT NULL,
    model_id text NOT NULL,
    dim integer NOT NULL,
    status text NOT NULL,
    CONSTRAINT embedding_generations_status_check CHECK ((status = ANY (ARRAY['building'::text, 'validating'::text, 'active'::text, 'retired'::text])))
);

ALTER TABLE ONLY public.embedding_generations FORCE ROW LEVEL SECURITY;


ALTER TABLE public.embedding_generations OWNER TO fa_owner;

--
-- Name: erasure_ledger; Type: TABLE; Schema: public; Owner: fa_owner
--

CREATE TABLE public.erasure_ledger (
    tenant_id uuid NOT NULL,
    doc_key_hash text NOT NULL,
    sha256 text NOT NULL,
    request_id uuid NOT NULL,
    requested_at timestamp with time zone DEFAULT now() NOT NULL
);

ALTER TABLE ONLY public.erasure_ledger FORCE ROW LEVEL SECURITY;


ALTER TABLE public.erasure_ledger OWNER TO fa_owner;

--
-- Name: erasure_proof; Type: TABLE; Schema: public; Owner: fa_owner
--

CREATE TABLE public.erasure_proof (
    tenant_id uuid NOT NULL,
    request_id uuid NOT NULL,
    stores_checked text[] NOT NULL,
    rows_removed jsonb NOT NULL,
    s3_probe_result jsonb NOT NULL,
    proved_at timestamp with time zone DEFAULT now() NOT NULL
);

ALTER TABLE ONLY public.erasure_proof FORCE ROW LEVEL SECURITY;


ALTER TABLE public.erasure_proof OWNER TO fa_owner;

--
-- Name: eval_scores; Type: TABLE; Schema: public; Owner: fa_owner
--

CREATE TABLE public.eval_scores (
    tenant_id uuid NOT NULL,
    id uuid NOT NULL,
    message_id uuid NOT NULL,
    judge_model text NOT NULL,
    metric text NOT NULL,
    score double precision NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);

ALTER TABLE ONLY public.eval_scores FORCE ROW LEVEL SECURITY;


ALTER TABLE public.eval_scores OWNER TO fa_owner;

--
-- Name: feedback; Type: TABLE; Schema: public; Owner: fa_owner
--

CREATE TABLE public.feedback (
    tenant_id uuid NOT NULL,
    id uuid NOT NULL,
    message_id uuid NOT NULL,
    user_id uuid NOT NULL,
    score smallint NOT NULL,
    comment text,
    CONSTRAINT feedback_score_check CHECK ((score = ANY (ARRAY['-1'::integer, 1])))
);

ALTER TABLE ONLY public.feedback FORCE ROW LEVEL SECURITY;


ALTER TABLE public.feedback OWNER TO fa_owner;

--
-- Name: ingest_jobs; Type: TABLE; Schema: public; Owner: fa_owner
--

CREATE TABLE public.ingest_jobs (
    tenant_id uuid NOT NULL,
    id uuid NOT NULL,
    source_id text NOT NULL,
    connector text NOT NULL,
    state text NOT NULL,
    attempts integer DEFAULT 0 NOT NULL,
    claimed_at timestamp with time zone,
    CONSTRAINT ingest_jobs_state_check CHECK ((state = ANY (ARRAY['queued'::text, 'running'::text, 'done'::text, 'failed'::text])))
);

ALTER TABLE ONLY public.ingest_jobs FORCE ROW LEVEL SECURITY;


ALTER TABLE public.ingest_jobs OWNER TO fa_owner;

--
-- Name: langfuse_usage; Type: TABLE; Schema: public; Owner: fa_owner
--

CREATE TABLE public.langfuse_usage (
    month date NOT NULL,
    units bigint DEFAULT 0 NOT NULL,
    CONSTRAINT langfuse_usage_month_check CHECK ((EXTRACT(day FROM month) = (1)::numeric))
);

ALTER TABLE ONLY public.langfuse_usage FORCE ROW LEVEL SECURITY;


ALTER TABLE public.langfuse_usage OWNER TO fa_owner;

--
-- Name: llm_ledger; Type: TABLE; Schema: public; Owner: fa_owner
--

CREATE TABLE public.llm_ledger (
    id uuid NOT NULL,
    ts timestamp with time zone DEFAULT now() NOT NULL,
    provider text NOT NULL,
    model text NOT NULL,
    tokens_in integer NOT NULL,
    tokens_out integer NOT NULL,
    cost_usd numeric NOT NULL,
    request_id text,
    tenant_id uuid,
    turn_id uuid,
    month date NOT NULL,
    estimated boolean DEFAULT false NOT NULL
);

ALTER TABLE ONLY public.llm_ledger FORCE ROW LEVEL SECURITY;


ALTER TABLE public.llm_ledger OWNER TO fa_owner;

--
-- Name: messages; Type: TABLE; Schema: public; Owner: fa_owner
--

CREATE TABLE public.messages (
    tenant_id uuid NOT NULL,
    id uuid NOT NULL,
    conversation_id uuid NOT NULL,
    turn_id uuid NOT NULL,
    role text NOT NULL,
    content text NOT NULL,
    status text NOT NULL,
    model text,
    prompt_version text,
    citations jsonb,
    retrieval_chunk_ids uuid[],
    retrieval_degraded boolean DEFAULT false NOT NULL,
    usage jsonb,
    refusal_code text,
    CONSTRAINT messages_status_check CHECK ((status = ANY (ARRAY['complete'::text, 'refused'::text, 'interrupted'::text, 'failed'::text])))
);

ALTER TABLE ONLY public.messages FORCE ROW LEVEL SECURITY;


ALTER TABLE public.messages OWNER TO fa_owner;

--
-- Name: outbox; Type: TABLE; Schema: public; Owner: fa_owner
--

CREATE TABLE public.outbox (
    tenant_id uuid NOT NULL,
    id uuid NOT NULL,
    aggregate_id uuid NOT NULL,
    aggregate_seq bigint NOT NULL,
    event_type text NOT NULL,
    schema_version integer NOT NULL,
    payload jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    published_at timestamp with time zone
);

ALTER TABLE ONLY public.outbox FORCE ROW LEVEL SECURITY;


ALTER TABLE public.outbox OWNER TO fa_owner;

--
-- Name: quarantine_items; Type: TABLE; Schema: public; Owner: fa_owner
--

CREATE TABLE public.quarantine_items (
    tenant_id uuid NOT NULL,
    id uuid NOT NULL,
    document_id uuid,
    bronze_sha256 text NOT NULL,
    stage text NOT NULL,
    rule text NOT NULL,
    detail text,
    CONSTRAINT quarantine_items_stage_check CHECK ((stage = ANY (ARRAY['scan'::text, 'contract'::text])))
);

ALTER TABLE ONLY public.quarantine_items FORCE ROW LEVEL SECURITY;


ALTER TABLE public.quarantine_items OWNER TO fa_owner;

--
-- Name: suitability_rules; Type: TABLE; Schema: public; Owner: fa_owner
--

CREATE TABLE public.suitability_rules (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    rule_name text NOT NULL,
    product_category text NOT NULL,
    client_risk_profile text NOT NULL,
    min_tier_required integer DEFAULT 1 NOT NULL,
    jurisdiction text NOT NULL,
    regulatory_ref text NOT NULL,
    rule_text text NOT NULL,
    last_reviewed_at date NOT NULL,
    created_at timestamp with time zone DEFAULT now(),
    CONSTRAINT suitability_rules_client_risk_profile_check CHECK ((client_risk_profile = ANY (ARRAY['conservative'::text, 'moderate'::text, 'aggressive'::text])))
);

ALTER TABLE ONLY public.suitability_rules FORCE ROW LEVEL SECURITY;


ALTER TABLE public.suitability_rules OWNER TO fa_owner;

--
-- Name: tenants; Type: TABLE; Schema: public; Owner: fa_owner
--

CREATE TABLE public.tenants (
    id uuid NOT NULL,
    slug text NOT NULL,
    kind text NOT NULL,
    home_cell text DEFAULT 'use1-a'::text NOT NULL,
    corpus_epoch bigint DEFAULT 0 NOT NULL,
    acl_version bigint DEFAULT 0 NOT NULL,
    active_embed_gen smallint DEFAULT 2 NOT NULL,
    llm_egress_ack boolean DEFAULT false NOT NULL,
    CONSTRAINT tenants_kind_check CHECK ((kind = ANY (ARRAY['firm'::text, 'public'::text, 'eval'::text])))
);

ALTER TABLE ONLY public.tenants FORCE ROW LEVEL SECURITY;


ALTER TABLE public.tenants OWNER TO fa_owner;

--
-- Name: turn_events; Type: TABLE; Schema: public; Owner: fa_owner
--

CREATE TABLE public.turn_events (
    tenant_id uuid NOT NULL,
    turn_id uuid NOT NULL,
    seq integer NOT NULL,
    user_id uuid NOT NULL,
    event text NOT NULL,
    data jsonb NOT NULL,
    request_hash text,
    expires_at timestamp with time zone NOT NULL
);

ALTER TABLE ONLY public.turn_events FORCE ROW LEVEL SECURITY;


ALTER TABLE public.turn_events OWNER TO fa_owner;

--
-- Name: users; Type: TABLE; Schema: public; Owner: fa_owner
--

CREATE TABLE public.users (
    tenant_id uuid NOT NULL,
    id uuid NOT NULL,
    idp_sub text NOT NULL,
    role text NOT NULL,
    tier smallint NOT NULL,
    jurisdictions text[] NOT NULL,
    CONSTRAINT users_jurisdictions_check CHECK ((jurisdictions <@ ARRAY['US'::text, 'EU'::text, 'UK'::text])),
    CONSTRAINT users_role_check CHECK ((role = ANY (ARRAY['advisor'::text, 'compliance'::text, 'admin'::text]))),
    CONSTRAINT users_tier_check CHECK (((tier >= 1) AND (tier <= 3)))
);

ALTER TABLE ONLY public.users FORCE ROW LEVEL SECURITY;


ALTER TABLE public.users OWNER TO fa_owner;

--
-- Name: v2_chunks; Type: TABLE; Schema: public; Owner: fa_owner
--

CREATE TABLE public.v2_chunks (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    document_id uuid NOT NULL,
    chunk_index integer NOT NULL,
    content text NOT NULL,
    embedding public.vector(1024) NOT NULL,
    jurisdiction text NOT NULL,
    tier_required integer NOT NULL,
    regulatory_ref text,
    last_reviewed_at date NOT NULL,
    source_title text NOT NULL,
    created_at timestamp with time zone DEFAULT now()
);

ALTER TABLE ONLY public.v2_chunks FORCE ROW LEVEL SECURITY;


ALTER TABLE public.v2_chunks OWNER TO fa_owner;

--
-- Name: v2_documents; Type: TABLE; Schema: public; Owner: fa_owner
--

CREATE TABLE public.v2_documents (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    title text NOT NULL,
    doc_type text NOT NULL,
    jurisdiction text NOT NULL,
    tier_required integer DEFAULT 1 NOT NULL,
    regulatory_ref text,
    last_reviewed_at date NOT NULL,
    product_category text,
    risk_level text,
    raw_content text NOT NULL,
    created_at timestamp with time zone DEFAULT now(),
    CONSTRAINT documents_doc_type_check CHECK ((doc_type = ANY (ARRAY['product_factsheet'::text, 'suitability_rule'::text, 'compliance_memo'::text, 'jurisdiction_disclosure'::text]))),
    CONSTRAINT documents_jurisdiction_check CHECK ((jurisdiction = ANY (ARRAY['US'::text, 'EU'::text, 'UK'::text, 'APAC'::text]))),
    CONSTRAINT documents_risk_level_check CHECK ((risk_level = ANY (ARRAY['conservative'::text, 'moderate'::text, 'aggressive'::text]))),
    CONSTRAINT documents_tier_required_check CHECK (((tier_required >= 1) AND (tier_required <= 4)))
);

ALTER TABLE ONLY public.v2_documents FORCE ROW LEVEL SECURITY;


ALTER TABLE public.v2_documents OWNER TO fa_owner;

--
-- Name: alembic_version alembic_version_pkc; Type: CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.alembic_version
    ADD CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num);


--
-- Name: chunks chunks_no_overlap; Type: CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.chunks
    ADD CONSTRAINT chunks_no_overlap EXCLUDE USING gist (tenant_id WITH =, document_id WITH =, section_path WITH =, chunk_index WITH =, kind WITH =, embed_gen WITH =, valid_range WITH &&) WHERE (upper_inf(system_range));


--
-- Name: chunks chunks_pkey; Type: CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.chunks
    ADD CONSTRAINT chunks_pkey PRIMARY KEY (tenant_id, id);


--
-- Name: conversations conversations_pkey; Type: CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.conversations
    ADD CONSTRAINT conversations_pkey PRIMARY KEY (tenant_id, id);


--
-- Name: document_versions document_versions_no_overlap; Type: CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.document_versions
    ADD CONSTRAINT document_versions_no_overlap EXCLUDE USING gist (tenant_id WITH =, doc_id WITH =, valid_range WITH &&) WHERE ((upper_inf(system_range) AND (status <> ALL (ARRAY['ingesting'::text, 'quarantined'::text, 'erased'::text]))));


--
-- Name: document_versions document_versions_pkey; Type: CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.document_versions
    ADD CONSTRAINT document_versions_pkey PRIMARY KEY (tenant_id, version_id);


--
-- Name: documents documents_pkey; Type: CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.documents
    ADD CONSTRAINT documents_pkey PRIMARY KEY (tenant_id, id);


--
-- Name: documents documents_tenant_id_doc_key_key; Type: CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.documents
    ADD CONSTRAINT documents_tenant_id_doc_key_key UNIQUE (tenant_id, doc_key);


--
-- Name: embedding_generations embedding_generations_pkey; Type: CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.embedding_generations
    ADD CONSTRAINT embedding_generations_pkey PRIMARY KEY (gen);


--
-- Name: erasure_ledger erasure_ledger_pkey; Type: CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.erasure_ledger
    ADD CONSTRAINT erasure_ledger_pkey PRIMARY KEY (tenant_id, doc_key_hash, sha256);


--
-- Name: erasure_proof erasure_proof_pkey; Type: CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.erasure_proof
    ADD CONSTRAINT erasure_proof_pkey PRIMARY KEY (tenant_id, request_id);


--
-- Name: eval_scores eval_scores_pkey; Type: CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.eval_scores
    ADD CONSTRAINT eval_scores_pkey PRIMARY KEY (tenant_id, id);


--
-- Name: feedback feedback_pkey; Type: CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.feedback
    ADD CONSTRAINT feedback_pkey PRIMARY KEY (tenant_id, id);


--
-- Name: ingest_jobs ingest_jobs_pkey; Type: CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.ingest_jobs
    ADD CONSTRAINT ingest_jobs_pkey PRIMARY KEY (tenant_id, id);


--
-- Name: langfuse_usage langfuse_usage_pkey; Type: CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.langfuse_usage
    ADD CONSTRAINT langfuse_usage_pkey PRIMARY KEY (month);


--
-- Name: llm_ledger llm_ledger_pkey; Type: CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.llm_ledger
    ADD CONSTRAINT llm_ledger_pkey PRIMARY KEY (id);


--
-- Name: messages messages_pkey; Type: CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.messages
    ADD CONSTRAINT messages_pkey PRIMARY KEY (tenant_id, id);


--
-- Name: outbox outbox_pkey; Type: CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.outbox
    ADD CONSTRAINT outbox_pkey PRIMARY KEY (tenant_id, id);


--
-- Name: quarantine_items quarantine_items_pkey; Type: CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.quarantine_items
    ADD CONSTRAINT quarantine_items_pkey PRIMARY KEY (tenant_id, id);


--
-- Name: suitability_rules suitability_rules_pkey; Type: CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.suitability_rules
    ADD CONSTRAINT suitability_rules_pkey PRIMARY KEY (id);


--
-- Name: tenants tenants_pkey; Type: CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.tenants
    ADD CONSTRAINT tenants_pkey PRIMARY KEY (id);


--
-- Name: tenants tenants_slug_key; Type: CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.tenants
    ADD CONSTRAINT tenants_slug_key UNIQUE (slug);


--
-- Name: turn_events turn_events_pkey; Type: CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.turn_events
    ADD CONSTRAINT turn_events_pkey PRIMARY KEY (tenant_id, turn_id, seq);


--
-- Name: users users_pkey; Type: CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (tenant_id, id);


--
-- Name: users users_tenant_id_idp_sub_key; Type: CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_tenant_id_idp_sub_key UNIQUE (tenant_id, idp_sub);


--
-- Name: v2_chunks v2_chunks_pkey; Type: CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.v2_chunks
    ADD CONSTRAINT v2_chunks_pkey PRIMARY KEY (id);


--
-- Name: v2_documents v2_documents_pkey; Type: CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.v2_documents
    ADD CONSTRAINT v2_documents_pkey PRIMARY KEY (id);


--
-- Name: chunks_access_idx; Type: INDEX; Schema: public; Owner: fa_owner
--

CREATE INDEX chunks_access_idx ON public.chunks USING btree (tenant_id, tier_required, jurisdiction);


--
-- Name: chunks_document_idx; Type: INDEX; Schema: public; Owner: fa_owner
--

CREATE INDEX chunks_document_idx ON public.chunks USING btree (tenant_id, document_id);


--
-- Name: chunks_embedding_gen1_hnsw; Type: INDEX; Schema: public; Owner: fa_owner
--

CREATE INDEX chunks_embedding_gen1_hnsw ON public.chunks USING hnsw (embedding public.halfvec_cosine_ops) WITH (m='16', ef_construction='64') WHERE ((kind = 'child'::text) AND (embed_gen = 1));


--
-- Name: chunks_embedding_gen2_hnsw; Type: INDEX; Schema: public; Owner: fa_owner
--

CREATE INDEX chunks_embedding_gen2_hnsw ON public.chunks USING hnsw (embedding public.halfvec_cosine_ops) WITH (m='16', ef_construction='64') WHERE ((kind = 'child'::text) AND (embed_gen = 2));


--
-- Name: chunks_hash_idx; Type: INDEX; Schema: public; Owner: fa_owner
--

CREATE INDEX chunks_hash_idx ON public.chunks USING btree (tenant_id, chunk_hash, embed_gen);


--
-- Name: chunks_identity; Type: INDEX; Schema: public; Owner: fa_owner
--

CREATE UNIQUE INDEX chunks_identity ON public.chunks USING btree (tenant_id, document_id, section_path, chunk_index, kind, chunk_hash, lower(valid_range), embed_gen) NULLS NOT DISTINCT WHERE upper_inf(system_range);


--
-- Name: chunks_parent_idx; Type: INDEX; Schema: public; Owner: fa_owner
--

CREATE INDEX chunks_parent_idx ON public.chunks USING btree (tenant_id, parent_id);


--
-- Name: chunks_tsv_gin; Type: INDEX; Schema: public; Owner: fa_owner
--

CREATE INDEX chunks_tsv_gin ON public.chunks USING gin (tsv);


--
-- Name: document_versions_idem; Type: INDEX; Schema: public; Owner: fa_owner
--

CREATE UNIQUE INDEX document_versions_idem ON public.document_versions USING btree (tenant_id, doc_id, version_key, bronze_sha256) WHERE upper_inf(system_range);


--
-- Name: idx_chunks_document_id; Type: INDEX; Schema: public; Owner: fa_owner
--

CREATE INDEX idx_chunks_document_id ON public.v2_chunks USING btree (document_id);


--
-- Name: idx_chunks_embedding; Type: INDEX; Schema: public; Owner: fa_owner
--

CREATE INDEX idx_chunks_embedding ON public.v2_chunks USING ivfflat (embedding public.vector_cosine_ops) WITH (lists='10');


--
-- Name: idx_chunks_jurisdiction; Type: INDEX; Schema: public; Owner: fa_owner
--

CREATE INDEX idx_chunks_jurisdiction ON public.v2_chunks USING btree (jurisdiction);


--
-- Name: idx_chunks_tier; Type: INDEX; Schema: public; Owner: fa_owner
--

CREATE INDEX idx_chunks_tier ON public.v2_chunks USING btree (tier_required);


--
-- Name: v2_chunks chunks_document_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.v2_chunks
    ADD CONSTRAINT chunks_document_id_fkey FOREIGN KEY (document_id) REFERENCES public.v2_documents(id) ON DELETE CASCADE;


--
-- Name: chunks chunks_embed_gen_fkey; Type: FK CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.chunks
    ADD CONSTRAINT chunks_embed_gen_fkey FOREIGN KEY (embed_gen) REFERENCES public.embedding_generations(gen);


--
-- Name: chunks chunks_tenant_id_document_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.chunks
    ADD CONSTRAINT chunks_tenant_id_document_id_fkey FOREIGN KEY (tenant_id, document_id) REFERENCES public.documents(tenant_id, id);


--
-- Name: chunks chunks_tenant_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.chunks
    ADD CONSTRAINT chunks_tenant_id_fkey FOREIGN KEY (tenant_id) REFERENCES public.tenants(id);


--
-- Name: chunks chunks_tenant_id_parent_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.chunks
    ADD CONSTRAINT chunks_tenant_id_parent_id_fkey FOREIGN KEY (tenant_id, parent_id) REFERENCES public.chunks(tenant_id, id);


--
-- Name: chunks chunks_tenant_id_version_first_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.chunks
    ADD CONSTRAINT chunks_tenant_id_version_first_id_fkey FOREIGN KEY (tenant_id, version_first_id) REFERENCES public.document_versions(tenant_id, version_id);


--
-- Name: chunks chunks_tenant_id_version_last_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.chunks
    ADD CONSTRAINT chunks_tenant_id_version_last_id_fkey FOREIGN KEY (tenant_id, version_last_id) REFERENCES public.document_versions(tenant_id, version_id);


--
-- Name: conversations conversations_tenant_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.conversations
    ADD CONSTRAINT conversations_tenant_id_fkey FOREIGN KEY (tenant_id) REFERENCES public.tenants(id);


--
-- Name: conversations conversations_tenant_id_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.conversations
    ADD CONSTRAINT conversations_tenant_id_user_id_fkey FOREIGN KEY (tenant_id, user_id) REFERENCES public.users(tenant_id, id);


--
-- Name: document_versions document_versions_tenant_id_doc_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.document_versions
    ADD CONSTRAINT document_versions_tenant_id_doc_id_fkey FOREIGN KEY (tenant_id, doc_id) REFERENCES public.documents(tenant_id, id);


--
-- Name: document_versions document_versions_tenant_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.document_versions
    ADD CONSTRAINT document_versions_tenant_id_fkey FOREIGN KEY (tenant_id) REFERENCES public.tenants(id);


--
-- Name: documents documents_tenant_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.documents
    ADD CONSTRAINT documents_tenant_id_fkey FOREIGN KEY (tenant_id) REFERENCES public.tenants(id);


--
-- Name: erasure_ledger erasure_ledger_tenant_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.erasure_ledger
    ADD CONSTRAINT erasure_ledger_tenant_id_fkey FOREIGN KEY (tenant_id) REFERENCES public.tenants(id);


--
-- Name: erasure_proof erasure_proof_tenant_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.erasure_proof
    ADD CONSTRAINT erasure_proof_tenant_id_fkey FOREIGN KEY (tenant_id) REFERENCES public.tenants(id);


--
-- Name: eval_scores eval_scores_tenant_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.eval_scores
    ADD CONSTRAINT eval_scores_tenant_id_fkey FOREIGN KEY (tenant_id) REFERENCES public.tenants(id);


--
-- Name: eval_scores eval_scores_tenant_id_message_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.eval_scores
    ADD CONSTRAINT eval_scores_tenant_id_message_id_fkey FOREIGN KEY (tenant_id, message_id) REFERENCES public.messages(tenant_id, id);


--
-- Name: feedback feedback_tenant_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.feedback
    ADD CONSTRAINT feedback_tenant_id_fkey FOREIGN KEY (tenant_id) REFERENCES public.tenants(id);


--
-- Name: feedback feedback_tenant_id_message_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.feedback
    ADD CONSTRAINT feedback_tenant_id_message_id_fkey FOREIGN KEY (tenant_id, message_id) REFERENCES public.messages(tenant_id, id);


--
-- Name: feedback feedback_tenant_id_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.feedback
    ADD CONSTRAINT feedback_tenant_id_user_id_fkey FOREIGN KEY (tenant_id, user_id) REFERENCES public.users(tenant_id, id);


--
-- Name: ingest_jobs ingest_jobs_tenant_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.ingest_jobs
    ADD CONSTRAINT ingest_jobs_tenant_id_fkey FOREIGN KEY (tenant_id) REFERENCES public.tenants(id);


--
-- Name: messages messages_tenant_id_conversation_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.messages
    ADD CONSTRAINT messages_tenant_id_conversation_id_fkey FOREIGN KEY (tenant_id, conversation_id) REFERENCES public.conversations(tenant_id, id);


--
-- Name: messages messages_tenant_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.messages
    ADD CONSTRAINT messages_tenant_id_fkey FOREIGN KEY (tenant_id) REFERENCES public.tenants(id);


--
-- Name: outbox outbox_tenant_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.outbox
    ADD CONSTRAINT outbox_tenant_id_fkey FOREIGN KEY (tenant_id) REFERENCES public.tenants(id);


--
-- Name: quarantine_items quarantine_items_tenant_id_document_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.quarantine_items
    ADD CONSTRAINT quarantine_items_tenant_id_document_id_fkey FOREIGN KEY (tenant_id, document_id) REFERENCES public.documents(tenant_id, id);


--
-- Name: quarantine_items quarantine_items_tenant_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.quarantine_items
    ADD CONSTRAINT quarantine_items_tenant_id_fkey FOREIGN KEY (tenant_id) REFERENCES public.tenants(id);


--
-- Name: tenants tenants_active_embed_gen_fkey; Type: FK CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.tenants
    ADD CONSTRAINT tenants_active_embed_gen_fkey FOREIGN KEY (active_embed_gen) REFERENCES public.embedding_generations(gen);


--
-- Name: turn_events turn_events_tenant_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.turn_events
    ADD CONSTRAINT turn_events_tenant_id_fkey FOREIGN KEY (tenant_id) REFERENCES public.tenants(id);


--
-- Name: turn_events turn_events_tenant_id_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.turn_events
    ADD CONSTRAINT turn_events_tenant_id_user_id_fkey FOREIGN KEY (tenant_id, user_id) REFERENCES public.users(tenant_id, id);


--
-- Name: users users_tenant_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: fa_owner
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_tenant_id_fkey FOREIGN KEY (tenant_id) REFERENCES public.tenants(id);


--
-- Name: alembic_version; Type: ROW SECURITY; Schema: public; Owner: fa_owner
--

ALTER TABLE public.alembic_version ENABLE ROW LEVEL SECURITY;

--
-- Name: alembic_version alembic_version_owner; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY alembic_version_owner ON public.alembic_version TO fa_owner USING (true) WITH CHECK (true);


--
-- Name: v2_chunks chunk_visibility; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY chunk_visibility ON public.v2_chunks FOR SELECT USING (((tier_required <= (current_setting('app.user_tier'::text))::integer) AND (jurisdiction = ANY (string_to_array(current_setting('app.user_jurisdictions'::text), ','::text)))));


--
-- Name: chunks; Type: ROW SECURITY; Schema: public; Owner: fa_owner
--

ALTER TABLE public.chunks ENABLE ROW LEVEL SECURITY;

--
-- Name: chunks chunks_eval_pin; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY chunks_eval_pin ON public.chunks AS RESTRICTIVE FOR SELECT TO fa_eval USING ((tenant_id = ANY (ARRAY['00000000-0000-7000-8000-000000000002'::uuid, '00000000-0000-7000-8000-000000000001'::uuid])));


--
-- Name: chunks chunks_select_app; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY chunks_select_app ON public.chunks FOR SELECT TO fa_app, fa_eval USING ((((tenant_id = (current_setting('app.tenant_id'::text))::uuid) OR (tenant_id = '00000000-0000-7000-8000-000000000001'::uuid)) AND (tier_required <= (current_setting('app.tier'::text))::integer) AND (jurisdiction = ANY (string_to_array(current_setting('app.jurisdictions'::text), ','::text)))));


--
-- Name: chunks chunks_worker; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY chunks_worker ON public.chunks TO fa_worker USING ((tenant_id = (current_setting('app.tenant_id'::text))::uuid)) WITH CHECK ((tenant_id = (current_setting('app.tenant_id'::text))::uuid));


--
-- Name: conversations; Type: ROW SECURITY; Schema: public; Owner: fa_owner
--

ALTER TABLE public.conversations ENABLE ROW LEVEL SECURITY;

--
-- Name: conversations conversations_app; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY conversations_app ON public.conversations TO fa_app USING (((tenant_id = (current_setting('app.tenant_id'::text))::uuid) AND (user_id = (current_setting('app.user_id'::text))::uuid))) WITH CHECK (((tenant_id = (current_setting('app.tenant_id'::text))::uuid) AND (user_id = (current_setting('app.user_id'::text))::uuid) AND (tenant_id <> '00000000-0000-7000-8000-000000000001'::uuid)));


--
-- Name: conversations conversations_eval; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY conversations_eval ON public.conversations FOR SELECT TO fa_eval USING (((tenant_id = (current_setting('app.tenant_id'::text))::uuid) AND (user_id = (current_setting('app.user_id'::text))::uuid)));


--
-- Name: conversations conversations_eval_pin; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY conversations_eval_pin ON public.conversations AS RESTRICTIVE FOR SELECT TO fa_eval USING ((tenant_id = ANY (ARRAY['00000000-0000-7000-8000-000000000002'::uuid, '00000000-0000-7000-8000-000000000001'::uuid])));


--
-- Name: document_versions; Type: ROW SECURITY; Schema: public; Owner: fa_owner
--

ALTER TABLE public.document_versions ENABLE ROW LEVEL SECURITY;

--
-- Name: document_versions document_versions_eval_pin; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY document_versions_eval_pin ON public.document_versions AS RESTRICTIVE FOR SELECT TO fa_eval USING ((tenant_id = ANY (ARRAY['00000000-0000-7000-8000-000000000002'::uuid, '00000000-0000-7000-8000-000000000001'::uuid])));


--
-- Name: document_versions document_versions_select_app; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY document_versions_select_app ON public.document_versions FOR SELECT TO fa_app, fa_eval USING ((((tenant_id = (current_setting('app.tenant_id'::text))::uuid) OR (tenant_id = '00000000-0000-7000-8000-000000000001'::uuid)) AND (EXISTS ( SELECT 1
   FROM public.documents d
  WHERE ((d.tenant_id = document_versions.tenant_id) AND (d.id = document_versions.doc_id))))));


--
-- Name: document_versions document_versions_worker; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY document_versions_worker ON public.document_versions TO fa_worker USING ((tenant_id = (current_setting('app.tenant_id'::text))::uuid)) WITH CHECK ((tenant_id = (current_setting('app.tenant_id'::text))::uuid));


--
-- Name: documents; Type: ROW SECURITY; Schema: public; Owner: fa_owner
--

ALTER TABLE public.documents ENABLE ROW LEVEL SECURITY;

--
-- Name: documents documents_eval_pin; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY documents_eval_pin ON public.documents AS RESTRICTIVE FOR SELECT TO fa_eval USING ((tenant_id = ANY (ARRAY['00000000-0000-7000-8000-000000000002'::uuid, '00000000-0000-7000-8000-000000000001'::uuid])));


--
-- Name: documents documents_select_app; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY documents_select_app ON public.documents FOR SELECT TO fa_app, fa_eval USING ((((tenant_id = (current_setting('app.tenant_id'::text))::uuid) OR (tenant_id = '00000000-0000-7000-8000-000000000001'::uuid)) AND (tier_required <= (current_setting('app.tier'::text))::integer) AND (jurisdiction = ANY (string_to_array(current_setting('app.jurisdictions'::text), ','::text)))));


--
-- Name: documents documents_worker; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY documents_worker ON public.documents TO fa_worker USING ((tenant_id = (current_setting('app.tenant_id'::text))::uuid)) WITH CHECK ((tenant_id = (current_setting('app.tenant_id'::text))::uuid));


--
-- Name: embedding_generations; Type: ROW SECURITY; Schema: public; Owner: fa_owner
--

ALTER TABLE public.embedding_generations ENABLE ROW LEVEL SECURITY;

--
-- Name: embedding_generations embedding_generations_read; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY embedding_generations_read ON public.embedding_generations FOR SELECT TO fa_app, fa_eval USING (true);


--
-- Name: embedding_generations embedding_generations_select_worker; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY embedding_generations_select_worker ON public.embedding_generations FOR SELECT TO fa_worker USING (true);


--
-- Name: embedding_generations embedding_generations_worker; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY embedding_generations_worker ON public.embedding_generations FOR UPDATE TO fa_worker USING (true) WITH CHECK (true);


--
-- Name: erasure_ledger; Type: ROW SECURITY; Schema: public; Owner: fa_owner
--

ALTER TABLE public.erasure_ledger ENABLE ROW LEVEL SECURITY;

--
-- Name: erasure_ledger erasure_ledger_worker; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY erasure_ledger_worker ON public.erasure_ledger TO fa_worker USING ((tenant_id = (current_setting('app.tenant_id'::text))::uuid)) WITH CHECK ((tenant_id = (current_setting('app.tenant_id'::text))::uuid));


--
-- Name: erasure_proof; Type: ROW SECURITY; Schema: public; Owner: fa_owner
--

ALTER TABLE public.erasure_proof ENABLE ROW LEVEL SECURITY;

--
-- Name: erasure_proof erasure_proof_worker; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY erasure_proof_worker ON public.erasure_proof TO fa_worker USING ((tenant_id = (current_setting('app.tenant_id'::text))::uuid)) WITH CHECK ((tenant_id = (current_setting('app.tenant_id'::text))::uuid));


--
-- Name: eval_scores; Type: ROW SECURITY; Schema: public; Owner: fa_owner
--

ALTER TABLE public.eval_scores ENABLE ROW LEVEL SECURITY;

--
-- Name: eval_scores eval_scores_worker; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY eval_scores_worker ON public.eval_scores TO fa_worker USING ((tenant_id = (current_setting('app.tenant_id'::text))::uuid)) WITH CHECK ((tenant_id = (current_setting('app.tenant_id'::text))::uuid));


--
-- Name: feedback; Type: ROW SECURITY; Schema: public; Owner: fa_owner
--

ALTER TABLE public.feedback ENABLE ROW LEVEL SECURITY;

--
-- Name: feedback feedback_app; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY feedback_app ON public.feedback TO fa_app USING (((tenant_id = (current_setting('app.tenant_id'::text))::uuid) AND (user_id = (current_setting('app.user_id'::text))::uuid))) WITH CHECK (((tenant_id = (current_setting('app.tenant_id'::text))::uuid) AND (user_id = (current_setting('app.user_id'::text))::uuid) AND (tenant_id <> '00000000-0000-7000-8000-000000000001'::uuid) AND (EXISTS ( SELECT 1
   FROM public.messages m
  WHERE ((m.tenant_id = feedback.tenant_id) AND (m.id = feedback.message_id))))));


--
-- Name: feedback feedback_eval; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY feedback_eval ON public.feedback FOR SELECT TO fa_eval USING (((tenant_id = (current_setting('app.tenant_id'::text))::uuid) AND (user_id = (current_setting('app.user_id'::text))::uuid)));


--
-- Name: feedback feedback_eval_pin; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY feedback_eval_pin ON public.feedback AS RESTRICTIVE FOR SELECT TO fa_eval USING ((tenant_id = ANY (ARRAY['00000000-0000-7000-8000-000000000002'::uuid, '00000000-0000-7000-8000-000000000001'::uuid])));


--
-- Name: ingest_jobs; Type: ROW SECURITY; Schema: public; Owner: fa_owner
--

ALTER TABLE public.ingest_jobs ENABLE ROW LEVEL SECURITY;

--
-- Name: ingest_jobs ingest_jobs_worker; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY ingest_jobs_worker ON public.ingest_jobs TO fa_worker USING ((tenant_id = (current_setting('app.tenant_id'::text))::uuid)) WITH CHECK ((tenant_id = (current_setting('app.tenant_id'::text))::uuid));


--
-- Name: langfuse_usage; Type: ROW SECURITY; Schema: public; Owner: fa_owner
--

ALTER TABLE public.langfuse_usage ENABLE ROW LEVEL SECURITY;

--
-- Name: langfuse_usage langfuse_usage_app; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY langfuse_usage_app ON public.langfuse_usage TO fa_app USING (true) WITH CHECK (true);


--
-- Name: langfuse_usage langfuse_usage_read; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY langfuse_usage_read ON public.langfuse_usage FOR SELECT TO fa_eval USING (true);


--
-- Name: llm_ledger; Type: ROW SECURITY; Schema: public; Owner: fa_owner
--

ALTER TABLE public.llm_ledger ENABLE ROW LEVEL SECURITY;

--
-- Name: llm_ledger llm_ledger_insert; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY llm_ledger_insert ON public.llm_ledger FOR INSERT TO fa_app WITH CHECK (true);


--
-- Name: llm_ledger llm_ledger_read; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY llm_ledger_read ON public.llm_ledger FOR SELECT TO fa_app, fa_eval USING (true);


--
-- Name: messages; Type: ROW SECURITY; Schema: public; Owner: fa_owner
--

ALTER TABLE public.messages ENABLE ROW LEVEL SECURITY;

--
-- Name: messages messages_app; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY messages_app ON public.messages TO fa_app USING (((tenant_id = (current_setting('app.tenant_id'::text))::uuid) AND (EXISTS ( SELECT 1
   FROM public.conversations c
  WHERE ((c.tenant_id = messages.tenant_id) AND (c.id = messages.conversation_id) AND (c.user_id = (current_setting('app.user_id'::text))::uuid)))))) WITH CHECK (((tenant_id = (current_setting('app.tenant_id'::text))::uuid) AND (EXISTS ( SELECT 1
   FROM public.conversations c
  WHERE ((c.tenant_id = messages.tenant_id) AND (c.id = messages.conversation_id) AND (c.user_id = (current_setting('app.user_id'::text))::uuid)))) AND (tenant_id <> '00000000-0000-7000-8000-000000000001'::uuid)));


--
-- Name: messages messages_eval; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY messages_eval ON public.messages FOR SELECT TO fa_eval USING (((tenant_id = (current_setting('app.tenant_id'::text))::uuid) AND (EXISTS ( SELECT 1
   FROM public.conversations c
  WHERE ((c.tenant_id = messages.tenant_id) AND (c.id = messages.conversation_id) AND (c.user_id = (current_setting('app.user_id'::text))::uuid))))));


--
-- Name: messages messages_eval_pin; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY messages_eval_pin ON public.messages AS RESTRICTIVE FOR SELECT TO fa_eval USING ((tenant_id = ANY (ARRAY['00000000-0000-7000-8000-000000000002'::uuid, '00000000-0000-7000-8000-000000000001'::uuid])));


--
-- Name: messages messages_worker; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY messages_worker ON public.messages FOR SELECT TO fa_worker USING ((tenant_id = (current_setting('app.tenant_id'::text))::uuid));


--
-- Name: outbox; Type: ROW SECURITY; Schema: public; Owner: fa_owner
--

ALTER TABLE public.outbox ENABLE ROW LEVEL SECURITY;

--
-- Name: outbox outbox_app; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY outbox_app ON public.outbox TO fa_app USING ((tenant_id = (current_setting('app.tenant_id'::text))::uuid)) WITH CHECK (((tenant_id = (current_setting('app.tenant_id'::text))::uuid) AND (tenant_id <> '00000000-0000-7000-8000-000000000001'::uuid)));


--
-- Name: outbox outbox_eval; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY outbox_eval ON public.outbox FOR SELECT TO fa_eval USING ((tenant_id = (current_setting('app.tenant_id'::text))::uuid));


--
-- Name: outbox outbox_eval_pin; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY outbox_eval_pin ON public.outbox AS RESTRICTIVE FOR SELECT TO fa_eval USING ((tenant_id = ANY (ARRAY['00000000-0000-7000-8000-000000000002'::uuid, '00000000-0000-7000-8000-000000000001'::uuid])));


--
-- Name: outbox outbox_worker; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY outbox_worker ON public.outbox TO fa_worker USING ((tenant_id = (current_setting('app.tenant_id'::text))::uuid)) WITH CHECK ((tenant_id = (current_setting('app.tenant_id'::text))::uuid));


--
-- Name: quarantine_items; Type: ROW SECURITY; Schema: public; Owner: fa_owner
--

ALTER TABLE public.quarantine_items ENABLE ROW LEVEL SECURITY;

--
-- Name: quarantine_items quarantine_items_worker; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY quarantine_items_worker ON public.quarantine_items TO fa_worker USING ((tenant_id = (current_setting('app.tenant_id'::text))::uuid)) WITH CHECK ((tenant_id = (current_setting('app.tenant_id'::text))::uuid));


--
-- Name: suitability_rules; Type: ROW SECURITY; Schema: public; Owner: fa_owner
--

ALTER TABLE public.suitability_rules ENABLE ROW LEVEL SECURITY;

--
-- Name: tenants; Type: ROW SECURITY; Schema: public; Owner: fa_owner
--

ALTER TABLE public.tenants ENABLE ROW LEVEL SECURITY;

--
-- Name: tenants tenants_eval_pin; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY tenants_eval_pin ON public.tenants AS RESTRICTIVE FOR SELECT TO fa_eval USING ((id = ANY (ARRAY['00000000-0000-7000-8000-000000000002'::uuid, '00000000-0000-7000-8000-000000000001'::uuid])));


--
-- Name: tenants tenants_select; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY tenants_select ON public.tenants FOR SELECT TO fa_app, fa_worker, fa_eval USING (((id = (current_setting('app.tenant_id'::text))::uuid) OR (id = '00000000-0000-7000-8000-000000000001'::uuid)));


--
-- Name: tenants tenants_update_worker; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY tenants_update_worker ON public.tenants FOR UPDATE TO fa_worker USING ((id = (current_setting('app.tenant_id'::text))::uuid)) WITH CHECK ((id = (current_setting('app.tenant_id'::text))::uuid));


--
-- Name: turn_events; Type: ROW SECURITY; Schema: public; Owner: fa_owner
--

ALTER TABLE public.turn_events ENABLE ROW LEVEL SECURITY;

--
-- Name: turn_events turn_events_app; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY turn_events_app ON public.turn_events TO fa_app USING (((tenant_id = (current_setting('app.tenant_id'::text))::uuid) AND (user_id = (current_setting('app.user_id'::text))::uuid))) WITH CHECK (((tenant_id = (current_setting('app.tenant_id'::text))::uuid) AND (user_id = (current_setting('app.user_id'::text))::uuid) AND (tenant_id <> '00000000-0000-7000-8000-000000000001'::uuid)));


--
-- Name: turn_events turn_events_eval; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY turn_events_eval ON public.turn_events FOR SELECT TO fa_eval USING (((tenant_id = (current_setting('app.tenant_id'::text))::uuid) AND (user_id = (current_setting('app.user_id'::text))::uuid)));


--
-- Name: turn_events turn_events_eval_pin; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY turn_events_eval_pin ON public.turn_events AS RESTRICTIVE FOR SELECT TO fa_eval USING ((tenant_id = ANY (ARRAY['00000000-0000-7000-8000-000000000002'::uuid, '00000000-0000-7000-8000-000000000001'::uuid])));


--
-- Name: users; Type: ROW SECURITY; Schema: public; Owner: fa_owner
--

ALTER TABLE public.users ENABLE ROW LEVEL SECURITY;

--
-- Name: users users_eval_pin; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY users_eval_pin ON public.users AS RESTRICTIVE FOR SELECT TO fa_eval USING ((tenant_id = ANY (ARRAY['00000000-0000-7000-8000-000000000002'::uuid, '00000000-0000-7000-8000-000000000001'::uuid])));


--
-- Name: users users_lookup; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY users_lookup ON public.users FOR SELECT TO fa_app USING (((tenant_id = (current_setting('app.tenant_id'::text))::uuid) AND (idp_sub = NULLIF(current_setting('app.idp_sub'::text, true), ''::text))));


--
-- Name: users users_select_app; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY users_select_app ON public.users FOR SELECT TO fa_app, fa_eval USING (((tenant_id = (current_setting('app.tenant_id'::text))::uuid) AND ((current_setting('app.role'::text) = 'admin'::text) OR (id = (current_setting('app.user_id'::text))::uuid))));


--
-- Name: users users_update_admin; Type: POLICY; Schema: public; Owner: fa_owner
--

CREATE POLICY users_update_admin ON public.users FOR UPDATE TO fa_app USING (((tenant_id = (current_setting('app.tenant_id'::text))::uuid) AND (tenant_id <> '00000000-0000-7000-8000-000000000001'::uuid) AND (current_setting('app.role'::text) = 'admin'::text))) WITH CHECK (((tenant_id = (current_setting('app.tenant_id'::text))::uuid) AND (tenant_id <> '00000000-0000-7000-8000-000000000001'::uuid) AND (current_setting('app.role'::text) = 'admin'::text)));


--
-- Name: v2_chunks; Type: ROW SECURITY; Schema: public; Owner: fa_owner
--

ALTER TABLE public.v2_chunks ENABLE ROW LEVEL SECURITY;

--
-- Name: v2_documents; Type: ROW SECURITY; Schema: public; Owner: fa_owner
--

ALTER TABLE public.v2_documents ENABLE ROW LEVEL SECURITY;

--
-- Name: SCHEMA public; Type: ACL; Schema: -; Owner: pg_database_owner
--

GRANT ALL ON SCHEMA public TO fa_owner;


--
-- Name: TABLE chunks; Type: ACL; Schema: public; Owner: fa_owner
--

GRANT SELECT ON TABLE public.chunks TO fa_app;
GRANT SELECT ON TABLE public.chunks TO fa_eval;
GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.chunks TO fa_worker;


--
-- Name: TABLE conversations; Type: ACL; Schema: public; Owner: fa_owner
--

GRANT SELECT,INSERT,UPDATE ON TABLE public.conversations TO fa_app;
GRANT SELECT ON TABLE public.conversations TO fa_eval;


--
-- Name: TABLE document_versions; Type: ACL; Schema: public; Owner: fa_owner
--

GRANT SELECT ON TABLE public.document_versions TO fa_app;
GRANT SELECT ON TABLE public.document_versions TO fa_eval;
GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.document_versions TO fa_worker;


--
-- Name: TABLE documents; Type: ACL; Schema: public; Owner: fa_owner
--

GRANT SELECT ON TABLE public.documents TO fa_app;
GRANT SELECT ON TABLE public.documents TO fa_eval;
GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.documents TO fa_worker;


--
-- Name: TABLE embedding_generations; Type: ACL; Schema: public; Owner: fa_owner
--

GRANT SELECT ON TABLE public.embedding_generations TO fa_app;
GRANT SELECT ON TABLE public.embedding_generations TO fa_eval;


--
-- Name: COLUMN embedding_generations.gen; Type: ACL; Schema: public; Owner: fa_owner
--

GRANT SELECT(gen) ON TABLE public.embedding_generations TO fa_worker;


--
-- Name: COLUMN embedding_generations.model_id; Type: ACL; Schema: public; Owner: fa_owner
--

GRANT SELECT(model_id) ON TABLE public.embedding_generations TO fa_worker;


--
-- Name: COLUMN embedding_generations.dim; Type: ACL; Schema: public; Owner: fa_owner
--

GRANT SELECT(dim) ON TABLE public.embedding_generations TO fa_worker;


--
-- Name: COLUMN embedding_generations.status; Type: ACL; Schema: public; Owner: fa_owner
--

GRANT SELECT(status),UPDATE(status) ON TABLE public.embedding_generations TO fa_worker;


--
-- Name: TABLE erasure_ledger; Type: ACL; Schema: public; Owner: fa_owner
--

GRANT INSERT ON TABLE public.erasure_ledger TO fa_worker;


--
-- Name: TABLE erasure_proof; Type: ACL; Schema: public; Owner: fa_owner
--

GRANT INSERT ON TABLE public.erasure_proof TO fa_worker;


--
-- Name: TABLE eval_scores; Type: ACL; Schema: public; Owner: fa_owner
--

GRANT INSERT ON TABLE public.eval_scores TO fa_worker;


--
-- Name: TABLE feedback; Type: ACL; Schema: public; Owner: fa_owner
--

GRANT SELECT,INSERT,UPDATE ON TABLE public.feedback TO fa_app;
GRANT SELECT ON TABLE public.feedback TO fa_eval;


--
-- Name: TABLE ingest_jobs; Type: ACL; Schema: public; Owner: fa_owner
--

GRANT SELECT,UPDATE ON TABLE public.ingest_jobs TO fa_worker;


--
-- Name: TABLE langfuse_usage; Type: ACL; Schema: public; Owner: fa_owner
--

GRANT SELECT,INSERT,UPDATE ON TABLE public.langfuse_usage TO fa_app;
GRANT SELECT ON TABLE public.langfuse_usage TO fa_eval;


--
-- Name: TABLE llm_ledger; Type: ACL; Schema: public; Owner: fa_owner
--

GRANT SELECT,INSERT ON TABLE public.llm_ledger TO fa_app;
GRANT SELECT ON TABLE public.llm_ledger TO fa_eval;


--
-- Name: TABLE messages; Type: ACL; Schema: public; Owner: fa_owner
--

GRANT SELECT,INSERT,UPDATE ON TABLE public.messages TO fa_app;
GRANT SELECT ON TABLE public.messages TO fa_eval;
GRANT SELECT ON TABLE public.messages TO fa_worker;


--
-- Name: TABLE outbox; Type: ACL; Schema: public; Owner: fa_owner
--

GRANT SELECT,INSERT,UPDATE ON TABLE public.outbox TO fa_app;
GRANT SELECT ON TABLE public.outbox TO fa_eval;
GRANT SELECT,UPDATE ON TABLE public.outbox TO fa_worker;


--
-- Name: TABLE quarantine_items; Type: ACL; Schema: public; Owner: fa_owner
--

GRANT SELECT,UPDATE ON TABLE public.quarantine_items TO fa_worker;


--
-- Name: TABLE suitability_rules; Type: ACL; Schema: public; Owner: fa_owner
--

GRANT ALL ON TABLE public.suitability_rules TO finadvisor_service;
GRANT SELECT ON TABLE public.suitability_rules TO finadvisor_app;


--
-- Name: TABLE tenants; Type: ACL; Schema: public; Owner: fa_owner
--

GRANT SELECT ON TABLE public.tenants TO fa_app;
GRANT SELECT ON TABLE public.tenants TO fa_eval;


--
-- Name: COLUMN tenants.id; Type: ACL; Schema: public; Owner: fa_owner
--

GRANT SELECT(id) ON TABLE public.tenants TO fa_worker;


--
-- Name: COLUMN tenants.corpus_epoch; Type: ACL; Schema: public; Owner: fa_owner
--

GRANT SELECT(corpus_epoch),UPDATE(corpus_epoch) ON TABLE public.tenants TO fa_worker;


--
-- Name: COLUMN tenants.active_embed_gen; Type: ACL; Schema: public; Owner: fa_owner
--

GRANT SELECT(active_embed_gen),UPDATE(active_embed_gen) ON TABLE public.tenants TO fa_worker;


--
-- Name: TABLE turn_events; Type: ACL; Schema: public; Owner: fa_owner
--

GRANT SELECT,INSERT,UPDATE ON TABLE public.turn_events TO fa_app;
GRANT SELECT ON TABLE public.turn_events TO fa_eval;


--
-- Name: TABLE users; Type: ACL; Schema: public; Owner: fa_owner
--

GRANT SELECT ON TABLE public.users TO fa_app;
GRANT SELECT ON TABLE public.users TO fa_eval;


--
-- Name: TABLE v2_chunks; Type: ACL; Schema: public; Owner: fa_owner
--

GRANT SELECT ON TABLE public.v2_chunks TO finadvisor_app;
GRANT ALL ON TABLE public.v2_chunks TO finadvisor_service;


--
-- Name: TABLE v2_documents; Type: ACL; Schema: public; Owner: fa_owner
--

GRANT ALL ON TABLE public.v2_documents TO finadvisor_service;
GRANT SELECT ON TABLE public.v2_documents TO finadvisor_app;


--
-- PostgreSQL database dump complete
--


