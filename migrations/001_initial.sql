CREATE TABLE document_events (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    company text NOT NULL,
    event_id text NOT NULL,
    document_id text NOT NULL,
    revision integer NOT NULL CHECK (revision > 0),
    operation text NOT NULL CHECK (operation IN ('upsert', 'withdraw')),
    supplier text,
    visibility text CHECK (visibility IN ('operations', 'finance')),
    excerpt text,
    payload jsonb NOT NULL,
    payload_hash char(64) NOT NULL,
    business_hash char(64) NOT NULL,
    outcome text NOT NULL CHECK (outcome IN ('applied', 'stale', 'duplicate_revision')),
    received_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (company, event_id),
    CHECK (
        (operation = 'upsert' AND supplier IS NOT NULL AND visibility IS NOT NULL AND excerpt IS NOT NULL)
        OR
        (operation = 'withdraw' AND supplier IS NULL AND visibility IS NULL AND excerpt IS NULL)
    )
);

CREATE INDEX document_events_revision_lookup
    ON document_events (company, document_id, revision);

CREATE TABLE documents (
    company text NOT NULL,
    document_id text NOT NULL,
    revision integer NOT NULL CHECK (revision > 0),
    operation text NOT NULL CHECK (operation IN ('upsert', 'withdraw')),
    supplier text,
    visibility text CHECK (visibility IN ('operations', 'finance')),
    excerpt text,
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (company, document_id),
    CHECK (
        (operation = 'upsert' AND supplier IS NOT NULL AND visibility IS NOT NULL AND excerpt IS NOT NULL)
        OR
        (operation = 'withdraw' AND supplier IS NULL AND visibility IS NULL AND excerpt IS NULL)
    )
);

CREATE INDEX documents_supplier_lookup
    ON documents (company, lower(btrim(supplier)))
    WHERE operation = 'upsert';

