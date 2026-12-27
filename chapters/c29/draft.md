::: chapter 29 | Retrieval | Embeddings and Vector Search | Turn text into vectors, cut documents into retrievable chunks, store and index them in PostgreSQL with pgvector, combine vector and full-text search, and measure whether retrieval actually works.

Two weeks after Atlas goes into internal beta, a new analyst at Pulse Labs asks it a simple question: "How much is the on-call stipend?" The answer sits in plain sight in `employee-handbook.md`. Atlas has the whole handbook. The model is capable. And yet the answer comes back vague, because the prompt never contained the right paragraph.

That is the retrieval problem. A language model can only reason over the text you put in its context window (Chapter 28), and you cannot paste every document into every request. You need a way to find the few paragraphs that matter for *this* question, in milliseconds, across thousands of documents, for the right user. Keyword search gets you part of the way, until someone asks about "smog" and the document says "PM2.5".

This chapter builds the retrieval layer of Atlas: embeddings, chunking, pgvector storage and indexes, hybrid search, and a way to measure whether any of it works. Chapter 30 wires it into a full RAG pipeline.

## What you will learn

- Explain what an embedding is and compute cosine similarity, dot product and Euclidean distance in NumPy, including why they agree on normalized vectors.
- Implement fixed-size, recursive, Markdown-aware and semantic chunking, and compare them on real documents.
- Create the canonical Atlas `chunks` table with a `vector(1536)` column and a generated `tsvector`, insert from psycopg and query with pgvector's distance operators.
- Choose between HNSW and IVFFlat indexes, read `EXPLAIN` plans and trade recall for latency with `ef_search` and `probes`.
- Build hybrid search with Reciprocal Rank Fusion in SQL, use it from SQLAlchemy and Django, and evaluate it with hit rate@k and MRR.

## Embeddings: meaning as geometry

An *embedding* is a fixed-length list of floating-point numbers that represents a piece of text. An embedding model is trained so that texts with similar meaning land close together in that space. "PM2.5 spiked in Kathmandu" and "Smog warning for the valley" share almost no words, yet a good model places them near each other, while "Annual leave carries over" lands far away.

Under the hood it is the transformer from Chapter 26 with a different head: it pools the token vectors into one vector per input and is trained on pairs of related texts so that distance tracks relatedness.

### Three ways to compare vectors

There are three common measures, and pgvector supports all of them:

- **Cosine similarity**: the cosine of the angle between two vectors, from -1 to 1. It ignores length and looks only at direction.
- **Dot product** (inner product): the sum of element-wise products. It grows with both alignment and length.
- **Euclidean (L2) distance**: the straight-line distance between the two points. Smaller is closer.

A toy example makes the differences concrete. Pretend our embedding has only three dimensions, loosely meaning "air quality", "weather" and "HR". The query vector points in the same direction as the first sentence but is twice as long.

@@include similarity.py | python | similarity.py@@

```output title="Output"
@@run similarity.py@@
```

Cosine calls the query and the first sentence identical (same direction). The dot product also rewards length, and L2 is not zero for the "identical" pair because the query is longer. The rankings agree here, but on unnormalized vectors they can disagree.

### Normalize, and the three measures agree

Most embedding APIs, including OpenAI's `text-embedding-3-small`, return vectors normalized to length 1. For unit vectors the dot product *is* the cosine similarity, and squared L2 distance is a simple function of it: ‖a − b‖² = 2 − 2·cos(a, b). Check it with two random 1536-dimensional vectors:

```pycon
>>> import numpy as np
>>> rng = np.random.default_rng(0)
>>> a, b = rng.normal(size=1536), rng.normal(size=1536)
>>> a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
>>> round(float(a @ b), 4), round(float(np.linalg.norm(a - b) ** 2), 4)
(-0.0015, 2.0029)
>>> round(2 - 2 * float(a @ b), 4)
2.0029
```

On normalized vectors all three measures rank identically. Note also that random directions in 1536 dimensions are nearly orthogonal; real embeddings are not random, so absolute scores are model-specific and only rankings are portable.

:::tip Cosine is the safe default
Use cosine distance unless you have a reason not to. It is correct whether or not vectors are normalized. If you *know* they are normalized, inner product gives identical rankings and saves a little arithmetic.
:::

## Embedding models: API, local and offline

You have three families of embedding models to choose from.

| Option | Example | Dimensions | Trade-off |
|---|---|---|---|
| Hosted API | `text-embedding-3-small` | 1536 (shortenable) | Strong quality, per-token cost, data leaves your network |
| Local open model | a sentence-transformers model | often 384–1024 | Free per call, needs CPU/GPU, you operate it |
| Lexical hashing | `HashingEmbeddings` (below) | any | Deterministic, offline, matches words not meaning |

Hosted models are the pragmatic default for Atlas: no infrastructure, and embedding is cheap next to generation because you pay only for input tokens, once per chunk and once per query (check current prices). Dimensions drive storage: a `vector(1536)` takes about 6 KB per chunk, so a million chunks is roughly 6 GB before indexing. And **the dimension is part of your schema**: every vector inserted into `vector(1536)` must have exactly 1536 values.

:::warning One model per index
Vectors from different models live in different spaces, even when the dimensions match. Never mix them in one column. Changing models means re-embedding everything.
:::

### `get_embeddings()`: configure, do not hard-code

Model names change often, so Atlas reads them from configuration. LangChain's `init_embeddings` accepts the same `provider:model` strings as `init_chat_model` (Chapter 27) and forwards keyword arguments such as `dimensions` to the provider class.

@@include services/atlas_ai/llm.py | python | services/atlas_ai/llm.py (get_embeddings)@@

The result implements LangChain's `Embeddings` interface: `embed_documents(list[str])` for ingestion batches and `embed_query(str)` for searches. Passing `dimensions=1536` pins the output to the column size.

### An offline embedding model for this chapter

Your CI pipeline should not need an API key to test retrieval code, and this book's runnable examples run offline. So they use a small deterministic embedder that hashes words and word pairs into 1536 buckets with scikit-learn's `HashingVectorizer`.

@@include services/atlas_ai/rag/embeddings.py | python | services/atlas_ai/rag/embeddings.py@@

Because it subclasses `Embeddings`, every function in this chapter accepts it or `OpenAIEmbeddings` unchanged. `alternate_sign=False` keeps components non-negative and `stop_words="english"` stops "the" from dominating. Be clear about what it is: a *lexical* model that cannot know "smog" relates to "PM2.5". It is fine for testing plumbing and a pessimistic baseline for vector search. In production the same code runs with the real model:

```pycon
>>> from services.atlas_ai.llm import get_embeddings
>>> emb = get_embeddings()  # reads ATLAS_EMBEDDING_MODEL
>>> vec = emb.embed_query("Who approves a production backfill?")
>>> len(vec), round(sum(x * x for x in vec), 3)
(1536, 1.0)
```

```output title="Output (sample)"
(1536, 1.0)
```

:::tsmap In TypeScript terms
`Embeddings` is an abstract base class playing the role of a TypeScript `interface` with `embedDocuments` and `embedQuery`. Python checks the contract at instantiation: forget `embed_query` and `HashingEmbeddings()` raises `TypeError`.
:::

## Chunking: cutting documents into retrievable pieces

A whole handbook embedded as one vector averages leave, hours, on-call pay and expenses into something close to none of them. So you split documents into *chunks* and retrieve chunks. Small chunks give precise vectors but can separate a fact from its context; large ones blur the vector and spend prompt budget. A few hundred to a thousand characters (about four characters per English token) is a sensible start, and measurement decides.

The Pulse Labs docs are seven Markdown files of 830 to 990 words with headings, tables and code blocks. All four chunkers return the same `Chunk` dataclass.

@@include services/atlas_ai/rag/chunking.py | python | services/atlas_ai/rag/chunking.py@@

### Fixed-size windows with overlap

`fixed_size_chunks` slides a window of `size` characters forward by `size - overlap`, so text cut at one boundary appears whole in the next chunk. It is fast but blind: in the handbook one chunk ends mid-row with `| Mourning (kriy`.

### Recursive splitting by structure

`recursive_chunks` tries the coarsest boundary first: `_split` breaks on blank lines, then newlines, sentence ends and spaces, hard-cutting only as a last resort, and `_merge` packs the pieces greedily back up to `size`. LangChain's `RecursiveCharacterTextSplitter` (Chapter 31) works the same way.

### Markdown-aware sections

`markdown_chunks` starts a section at every `#` to `###` heading and falls back to the recursive splitter for oversized sections. Two details matter:

- **Code fences.** The runbook's bash comment `# Rerun one day` looks like a heading; tracking `in_fence` stops it splitting the code block.
- **Breadcrumbs.** Each chunk starts with its heading path, so a table row saying "18 working days per year" carries "Employee Handbook" and "Leave policy" into its vector and full-text index. It is often the cheapest retrieval win available.

```pycon
>>> from pathlib import Path
>>> from services.atlas_ai.rag.chunking import markdown_chunks
>>> chunks = markdown_chunks(Path("data/docs/employee-handbook.md").read_text())
>>> len(chunks)
9
>>> chunks[2].content.splitlines()[0]
'Pulse Labs Employee Handbook > Leave policy'
>>> chunks[2].metadata
{'headings': ['Pulse Labs Employee Handbook', 'Leave policy']}
```

### Semantic chunking

`semantic_chunks` embeds each sentence and starts a new chunk where neighbor similarity falls into the bottom 20 percent, where the topic most likely changes. It costs an embedding per sentence, and with a lexical embedder "topic change" means "vocabulary change".

### Comparing the strategies

A short script, `compare_chunkers.py` in the companion code, runs all four on the seven documents and prints chunk counts and sizes in characters (it calls each chunker and feeds the lengths to `statistics.mean` and `median`).

```console title="Terminal"
$ uv run python compare_chunkers.py
@@run compare_chunkers.py@@
```

Fixed windows are 800 characters by construction; recursive chunks stop at paragraph ends; Markdown chunks follow the 7–10 sections per document (the maximum exceeds 1,200 because the breadcrumb is added after splitting); semantic chunks vary most. Which is *better* needs a labeled question set, built in the last section.

## pgvector: vectors inside PostgreSQL

You could use a dedicated vector database. For Atlas, PostgreSQL with pgvector is the better first choice: chunks live next to the documents and users they belong to, with transactions, joins, backups and full-text search you already know. Dedicated engines earn their place at hundreds of millions of vectors.

### Setting up the database

This chapter uses its own database. Create it and enable the extension (pgvector 0.6 is installed here):

```console title="Terminal"
$ createdb -h localhost -U postgres c29
$ psql -h localhost -U postgres -d c29 -c "CREATE EXTENSION IF NOT EXISTS vector;"
CREATE EXTENSION
$ psql -h localhost -U postgres -d c29 -tc \
    "SELECT extversion FROM pg_extension WHERE extname = 'vector'"
 0.6.0
```

### The canonical `chunks` table

Atlas uses this table from here to the capstone: one row per chunk.

@@include sql/chunks.sql | sql | sql/chunks.sql@@

A few choices deserve explanation:

- `vector(1536)` fixes the dimension; a wrong-sized vector fails loudly.
- `tsv` is a **generated column**: PostgreSQL computes it on every write, so full-text data never drifts from the text. The `'english'` configuration stems words and drops stop words.
- `UNIQUE (document_id, chunk_index)` makes re-ingestion an upsert, like `readings` in Chapter 17.
- `owner_id` enforces multi-tenancy; every query filters on it. (In the `atlas` database `document_id` also references the Django documents table.)

### Inserting with psycopg

The `pgvector` Python package's `register_vector(conn)` teaches psycopg to send NumPy arrays as `vector` values and return `vector` columns as arrays.

@@include services/atlas_ai/rag/store.py | python | services/atlas_ai/rag/store.py@@

`index_document` embeds all chunks in one batched call (far faster than one call per chunk) and upserts them in one transaction. The `DELETE` removes trailing chunks when a document gets shorter. Chapter 30 grows this into `ingest_document` with content hashing and status updates. A short driver indexes the seven documents for owner 1:

@@include index_docs.py | python | index_docs.py@@

```console title="Terminal"
$ uv run python index_docs.py
@@run index_docs.py@@
```

### Distance operators

pgvector's operators all return a *distance*, so smaller is closer:

| Operator | Distance | Index operator class |
|---|---|---|
| `<->` | Euclidean (L2) | `vector_l2_ops` |
| `<=>` | cosine distance (1 − cosine similarity) | `vector_cosine_ops` |
| `<#>` | *negative* inner product | `vector_ip_ops` |

To display a cosine *similarity*, compute `1 - (embedding <=> query)`.

## Indexing: HNSW vs IVFFlat

Without an index, a vector query scans and sorts every row: exact, but linear in table size. pgvector offers two *approximate nearest neighbor* (ANN) indexes:

- **IVFFlat** clusters vectors into `lists` buckets with k-means at build time; a query scans the `probes` nearest buckets. Builds are fast, but centroids come from the rows present at build time.
- **HNSW** builds a layered graph linking each vector to `m` neighbors; a query walks it greedily with a candidate list of size `ef_search`. Builds are slower, but recall is high and inserts keep it healthy.

### Measuring the trade-off

Recall is the fraction of the true top-10 neighbors that the index returns. The companion script `bench_indexes.py` bulk-loads 20,000 synthetic 1536-dimensional unit vectors (clustered, like real embeddings, rather than uniform noise) into a `bench` table with `COPY ... FROM STDIN`, computes the exact top 10 for 50 queries in NumPy, and then times the same query under each configuration:

```python title="bench_indexes.py (excerpt)"
QUERY = "SELECT id FROM bench ORDER BY embedding <=> %s LIMIT 10"

conn.execute(
    "CREATE INDEX bench_hnsw ON bench "
    "USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64)"
)
for ef in (10, 40, 100):
    conn.execute(f"SET hnsw.ef_search = {ef}")  # a plain session setting
    measure(conn, f"hnsw ef_search={ef}")  # mean latency and recall@10
```

The IVFFlat half is the same with `USING ivfflat ... WITH (lists = 100)` and `SET ivfflat.probes`. Both knobs are ordinary session settings, so you can tune them per connection or per query without rebuilding anything.

```console title="Terminal"
$ uv run python bench_indexes.py
method                          latency recall@10
exact (no index)               104.1 ms      1.00
ivfflat build                    4.6 s
ivfflat probes=1                 1.4 ms      0.67
ivfflat probes=10                4.4 ms      0.74
hnsw build                      31.3 s
hnsw ef_search=10                1.3 ms      0.72
hnsw ef_search=40                2.0 ms      1.00
hnsw ef_search=100               3.6 ms      1.00
```

Your timings will differ, but the shape is typical. Both indexes are 25 to 80 times faster than the exact scan. IVFFlat builds quickly but misses a quarter of the true neighbors even at 10 probes on these overlapping clusters; HNSW builds about seven times slower and reaches full recall at the default `ef_search=40`. Atlas ingests continuously, so the `chunks` table uses HNSW.

:::underhood What `ef_search` and `m` actually control
`m` (default 16) is links per node: more means better recall and a bigger index. `ef_construction` (default 64) is the build-time candidate list. `ef_search` (default 40) is the query-time candidate list and also caps how many rows one index scan returns, which matters for filtering.
:::

### Reading the plan

`EXPLAIN` tells you whether a query uses the index. The operator in `ORDER BY` must match the index's operator class: the HNSW index was built with `vector_cosine_ops`, so only `<=>` can use it.

```console title="Terminal"
$ psql -h localhost -U postgres -d c29
c29=# EXPLAIN (ANALYZE, COSTS OFF) SELECT id FROM bench
c29-#   ORDER BY embedding <=> (SELECT embedding FROM bench WHERE id = 42) LIMIT 10;
 Limit (actual time=13.476..13.644 rows=10 loops=1)
   InitPlan 1 (returns $0)
     ->  Index Scan using bench_pkey on bench bench_1 (actual time=0.024..0.025 ...
           Index Cond: (id = 42)
   ->  Index Scan using bench_hnsw on bench (actual time=13.474..13.639 rows=10 ...
         Order By: (embedding <=> $0)
 Execution Time: 13.697 ms
c29=# EXPLAIN (ANALYZE, COSTS OFF) SELECT id FROM bench
c29-#   ORDER BY embedding <-> (SELECT embedding FROM bench WHERE id = 42) LIMIT 10;
 Limit (actual time=364.018..364.022 rows=10 loops=1)
   ...
   ->  Sort (actual time=364.016..364.018 rows=10 loops=1)
         Sort Key: ((bench.embedding <-> $0))
         Sort Method: top-N heapsort  Memory: 25kB
         ->  Seq Scan on bench (actual time=0.037..357.175 rows=20000 loops=1)
 Execution Time: 364.067 ms
```

The first plan uses `bench_hnsw`. The second uses `<->`, which a cosine index cannot serve, so PostgreSQL scans and sorts: 27 times slower, with nearly identical results on normalized vectors, which is why this bug survives code review. An ANN index also needs `ORDER BY distance LIMIT k`.

### Filtering and the `ef_search` trap

Atlas always filters by owner. An HNSW scan returns up to `ef_search` candidates and *then* applies `WHERE owner_id = ...`; if the owner holds 2 percent of chunks, 40 candidates contain on average less than one of theirs, and you get fewer rows than `LIMIT`. Remedies: raise `hnsw.ef_search` for filtered queries, partition by tenant, or use partial indexes for large tenants.

:::version pgvector versions
This chapter targets pgvector 0.6. Version 0.7 added `halfvec` and `sparsevec` types, and 0.8 added iterative index scans that keep walking the graph until enough rows pass a filter. The Python package exposes `HalfVector` regardless, but a 0.6 server lacks the type; check `extversion` first.
:::

## Hybrid search with Reciprocal Rank Fusion

Vector search finds paraphrases; full-text search finds exact tokens such as `INC-2025-007` or `PulseNullRateHigh`, which embeddings handle poorly. Hybrid search runs both and merges the results.

### A full-text gotcha first

`websearch_to_tsquery` parses input like a search box, joining words with AND. That is wrong for a question:

```console title="Terminal"
$ psql -h localhost -U postgres -d c29 -tc \
    "SELECT websearch_to_tsquery('english', 'How much is the on-call stipend per week')"
 'much' & 'on-cal' <2> 'call' & 'stipend' & 'per' & 'week'
```

No chunk contains every term, so it returns nothing. Rewriting `&` to `|` (OR) on the parsed query, in SQL, and letting `ts_rank` reward chunks matching more terms works much better.

### Reciprocal Rank Fusion

Cosine similarities and `ts_rank` values are on incompatible scales. *Reciprocal Rank Fusion* (RRF) ignores scores and uses ranks. Each chunk gets

score(d) = Σ 1 / (k + rank_i(d))

summed over the lists it appears in, with k conventionally 60. A chunk ranked first in both lists scores 2/61; k damps the gap between ranks, so agreement matters more than one top placement.


It fits in one SQL statement, one round trip:

@@include services/atlas_ai/rag/search.py | python | services/atlas_ai/rag/search.py@@

```dot caption="Hybrid retrieval: two ranked lists fused by rank, not by score." maxh="70mm"
  rankdir=LR;
  q [label="Question", @human];
  emb [label="embed_query", @llm];
  vec [label="HNSW\n<=>", @data];
  fts [label="GIN\ntsv @@", @data];
  rrf [label="RRF\nk = 60", @tool];
  out [label="Top-k\nchunks", @io];
  q -> emb -> vec -> rrf;
  q -> fts -> rrf;
  rrf -> out;
```

The `vector` CTE ranks the `pool` nearest chunks (its `ORDER BY ... LIMIT` lets HNSW serve it); `keyword` does the same with the OR query, where `CAST(... AS tsquery)` avoids re-stemming lexemes; `fused` stacks both with `UNION ALL` and sums 1/(k + rank). User values travel only as named parameters; the f-string splices in a constant fragment, never user text (Chapter 37). Here are the three modes for the analyst's question:

@@include try_search.py | python | try_search.py@@

```console title="Terminal"
$ uv run python try_search.py
@@run try_search.py@@
```

All three rank "On-call compensation" first, and hybrid scores sit near 2/61 ≈ 0.033 because the top chunks rank highly in both lists. One question proves little, though.


## Vector search from SQLAlchemy and Django

The FastAPI service and the Django app can both reach the `chunks` table through their ORMs.

### SQLAlchemy

`pgvector.sqlalchemy.Vector` is a column type with comparators such as `cosine_distance` and `l2_distance`.

@@include sa_search.py | python | sa_search.py@@

```console title="Terminal"
$ uv run python sa_search.py
@@run sa_search.py@@
```

The attribute is `meta` because `metadata` is reserved on declarative classes; the first `mapped_column` argument keeps the column name. `cosine_distance` compiles to `<=>`, so HNSW applies.

### Django

`pgvector.django` provides `VectorField`, distance expressions such as `CosineDistance`, and `HnswIndex`/`IvfflatIndex`. This script configures Django inline; in Atlas the model lives in the `documents` app.

@@include dj_search.py | python | dj_search.py@@

```console title="Terminal"
$ uv run python dj_search.py
@@run dj_search.py@@
```

Same answer, different ORM. `managed = False` leaves the DDL to the AI service; if Django owned the table, a migration would start with `VectorExtension()` and create the `HnswIndex`, whose `opclasses` make it a cosine index.

## Evaluating retrieval

Every choice so far changes which chunks come back. Retrieval is easier to evaluate than generation: given a question and the chunk that answers it, check where that chunk landed.

### The golden set and the metrics

The companion data includes `data/eval/atlas_golden.jsonl`: 30 questions about the Pulse Labs docs, each with an `expected_doc` (a file name, a list of files for multi-document questions, or `null` for unanswerable ones) and `must_include` facts that a correct answer contains:

```json title="data/eval/atlas_golden.jsonl (one line, wrapped)"
{"id": "q03", "question": "How much is the on-call stipend per week?",
 "expected_doc": "employee-handbook.md",
 "must_include": ["NPR 6,000", "NPR 1,000 per hour"], "type": "factual"}
```

A relevant chunk comes from an expected document *and* contains a `must_include` fact. With only seven documents, "right file" alone is nearly always true and says nothing about chunking.

Two metrics cover most needs:

- **Hit rate@k**: the fraction of questions with at least one relevant chunk in the top k. It answers "will the answer be in the prompt?" for a prompt of k chunks.
- **MRR** (Mean Reciprocal Rank): the average of 1/rank of the first relevant chunk (0 if none). A hit at rank 1 scores 1, at rank 2 scores 0.5. It rewards putting the answer first.

@@include services/atlas_ai/rag/evaluate.py | python | services/atlas_ai/rag/evaluate.py@@

Unanswerable questions are skipped; abstention is an answer-level property (Chapter 35). `evaluate` takes any function from question to hits.

### Running the comparison

The experiment re-indexes the corpus with each chunker and runs all 27 answerable questions through each search mode.

@@include run_eval.py | python | run_eval.py@@

```console title="Terminal"
$ uv run python run_eval.py
@@run run_eval.py@@
```

```figure src="figures/c29-retrieval-mrr.png" caption="MRR on 27 golden questions by chunking strategy and search mode, with the offline hashing embedder." width="88%"
```

### Reading the results honestly

Three findings stand out, and the first one may surprise you.

1. **Keyword beats vector here.** The hashing embedder is a crude bag-of-words, while full-text search has stemming and real ranking, and most golden questions reuse the documents' vocabulary. A real embedding model usually narrows the gap, especially on paraphrases; rerun with `ATLAS_EMBEDDING_MODEL` set to get your own numbers.
2. **Hybrid wins on recall.** With fixed or Markdown chunks it puts every answer in the top five (hit@5 = 1.00). Its hit@1 sits between its inputs because RRF averages ranks; a reranker (Chapter 30) fixes the top slot.
3. **Chunking differences are small.** Markdown chunks give the best vector MRR (0.73) thanks to breadcrumbs. With 27 questions, one question is 0.04 of hit rate, so smaller gaps are noise.

Atlas therefore uses Markdown chunks and hybrid search. The bigger win is the harness: it answers "did that help?" in seconds, in CI, without an API key.

:::note Retrieval metrics are necessary, not sufficient
A perfect hit rate means the answer reached the prompt, not that the model used it. Chapter 35 adds answer-level evaluation on the same golden set.
:::

## Project checkpoint

:::project Atlas: the retrieval layer
After this chapter the Atlas AI service has its storage and search foundations:

- [ ] `services/atlas_ai/llm.py` gains `get_embeddings()`, configured by `ATLAS_EMBEDDING_MODEL` (`openai:text-embedding-3-small` in production, `local:hashing` offline), always 1536 dimensions.
- [ ] `services/atlas_ai/rag/embeddings.py`: `HashingEmbeddings` for tests and CI.
- [ ] `services/atlas_ai/rag/chunking.py`: the `Chunk` dataclass and four chunkers; Atlas uses `markdown_chunks`.
- [ ] The canonical `chunks` table with `vector(1536)`, generated `tsv`, HNSW cosine index, GIN index and `UNIQUE (document_id, chunk_index)`.
- [ ] `services/atlas_ai/rag/store.py` and `search.py`: idempotent indexing and vector, keyword and hybrid RRF search, always filtered by `owner_id`.
- [ ] `services/atlas_ai/rag/evaluate.py`: hit rate@k and MRR on `atlas_golden.jsonl`.

Chapter 30 wraps `ChunkSearch.hybrid` into the canonical `retrieve(query, owner_id, k=6)`, builds `ingest_document` on top of `index_document`, and adds the answer step with citations.
:::

## Common pitfalls and best practices

- **Mixing embedding models in one index.** Vectors from different models are not comparable, even at the same dimension. Record the model name in metadata, and re-embed everything when you switch.
- **Using an operator the index cannot serve.** A cosine index (`vector_cosine_ops`) only accelerates `<=>`. Check every new query with `EXPLAIN`; a `Seq Scan` under a `Sort` means the index was not used.
- **Forgetting `LIMIT` on vector queries.** ANN indexes serve `ORDER BY distance LIMIT k` only. Without a limit, PostgreSQL sorts the whole table.
- **Filtering after an HNSW scan without enough candidates.** `ef_search` caps the candidates before the `WHERE` filter runs. Raise it for selective filters, or partition by tenant at scale.
- **Feeding questions to an AND-only full-text query.** `websearch_to_tsquery` requires every term. Rewrite to OR for natural-language questions and let `ts_rank` sort them out.
- **Chunking without structure.** Fixed windows split table rows and code blocks. Prefer heading-aware chunks, skip headings inside code fences, and prefix every chunk with its heading path.
- **Tuning by anecdote.** One good-looking query proves nothing. Keep a golden set with fact-level relevance labels and rerun hit rate@k and MRR on every change to chunking, embedding or search.

## Key takeaways

- An embedding maps text to a vector in which distance tracks meaning; on normalized vectors, cosine, dot product and L2 rank results identically.
- Embedding models are configuration: one model per index, the dimension fixed in the schema, and a deterministic offline embedder for tests.
- Chunking decides what can be retrieved; structure-aware chunks with heading breadcrumbs are a strong, cheap default.
- PostgreSQL with pgvector stores chunks, vectors and full-text side by side; HNSW gives high recall at low latency and tolerates continuous inserts.
- Hybrid search with Reciprocal Rank Fusion combines the strengths of vector and keyword search using ranks only, in a single SQL statement.
- Retrieval quality is measurable in seconds with hit rate@k and MRR on a labeled question set; measure before and after every change.

## Hands-on exercises

1. **Tune the chunk size.** Run `run_eval.py` with `markdown_chunks` at `max_size` 400, 800, 1200 and 2000, and with `fixed_size_chunks` at overlaps 0, 100 and 200. Hint: wrap each configuration in a `lambda` and add it to the `chunkers` dict; plot MRR against size. *Done when:* you have a table or chart of hit@5 and MRR for at least six configurations and a one-paragraph recommendation.
2. **Tune RRF.** Add parameters to `ChunkSearch.hybrid` that weight the two lists (multiply each term by `w_vector` or `w_keyword`), and evaluate `rrf_k` values of 10, 60 and 200. Hint: the weights go inside the `sum(...)` in the `fused` CTE, so you need to keep track of which list each row came from. *Done when:* you can state which setting maximizes hit@1 on the golden set and by how much it changes hit@5.
3. **Measure filtered recall (open-ended).** Give 2 percent of `bench` rows `owner_id = 7` and measure recall@10 of filtered queries with HNSW at `ef_search` 40, 200 and 1000. Hint: compute exact answers in NumPy over that owner's rows. *Done when:* you can explain, with numbers, when a filtered HNSW query returns fewer than 10 rows and which setting fixes it on this data.
