CREATE TABLE IF NOT EXISTS papers (
    id INTEGER PRIMARY KEY,
    source TEXT NOT NULL,
    external_id TEXT NOT NULL,
    title TEXT NOT NULL,
    abstract TEXT NOT NULL,
    authors_json TEXT NOT NULL CHECK (json_type(authors_json) = 'array'),
    primary_category TEXT NOT NULL,
    additional_categories_json TEXT NOT NULL DEFAULT '[]'
        CHECK (json_type(additional_categories_json) = 'array'),
    published_at TEXT NOT NULL,
    updated_at TEXT,
    original_url TEXT NOT NULL,
    ingested_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (source, external_id)
);

CREATE INDEX IF NOT EXISTS papers_category_idx ON papers (primary_category);
CREATE INDEX IF NOT EXISTS papers_published_idx ON papers (published_at);

CREATE TABLE IF NOT EXISTS embedding_index_config (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    model_id TEXT NOT NULL,
    dimension INTEGER NOT NULL CHECK (dimension > 0)
);

CREATE TABLE IF NOT EXISTS paper_embeddings (
    paper_id INTEGER PRIMARY KEY REFERENCES papers(id) ON DELETE CASCADE,
    input_hash TEXT NOT NULL CHECK (length(input_hash) = 64),
    vector BLOB NOT NULL,
    indexed_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
