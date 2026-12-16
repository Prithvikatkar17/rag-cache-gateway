# Build log

## Step 1: Settings, Redis connection, indexes

- **Settings in one file:** every number and name the project uses (Redis host, model name, vector dimension, similarity threshold 0.90, TTL, RRF k, top-k, index names and key prefixes) lives in `app/config.py`, so I change a value in one place instead of searching the code. The 0.90 threshold comes from my own measurements (my highest "trap" pair scored 0.841 and my lowest near-duplicate 0.933). Values can also be overridden with environment variables or a `.env` file.
- **Two indexes:** `idx:docs` (prefix `doc:`, text field `content`) holds the document chunks, and `idx:cache` (prefix `cache:`, text field `prompt`) holds cached questions. Both have an `embedding` vector field (HNSW, FLOAT32, 384 dimensions, COSINE). The prefix is what links stored hashes to their index.
- **Create only if missing:** `_ensure_index` first calls `FT.INFO`, and creates the index only if Redis says it doesn't exist (catching `ResponseError`, not every exception). My experiments dropped and recreated the index on every run, but here the cache has to survive restarts. I tested this by starting the app twice: the second start had no errors and both indexes were still there.
- **Gotchas:** the vector dimension must match the embedding model (384), `decode_responses=False` is needed so float32 bytes survive, and old test keys (`cache:1` from my experiments) had to be deleted because they matched the new `cache:` prefix.

## Step 2: Embedding model

- **Load once:** the model is loaded a single time at startup (in `lifespan`) and shared by every request. Loading takes seconds and a few hundred MB of memory, so doing it per request would be far too slow. `load()` also checks the model's output size against `VECTOR_DIMENSION` and fails immediately if they differ.
- **float32 and threads:** embeddings are forced to float32 because the Redis index is FLOAT32 with 384 dimensions (1,536 bytes per vector; a default float64 vector would be 3,072 and wrong). `model.encode` is blocking code, so the API calls `aembed`, which runs it in a worker thread with `asyncio.to_thread`. My check: 20 embeddings blocked the event loop for 0.78 s (the background ticker ran 0 times), while the threaded version kept it responsive (ticker ran 11 times in 0.59 s). Each embedding takes about 30 to 40 ms on my laptop.


## Step 3: Loading documents

- **From text file to stored chunks:** `seed_documents` reads the `.txt` files in `data/source_docs`, cuts each into word chunks (size 30, overlap 8, set in `config.py`), embeds all chunks in one batch inside a worker thread, and writes each chunk as a hash (`doc:<source>:<n>` with `content`, `source`, `chunk`, `embedding`) using one Redis pipeline, which sends the writes in a single round trip. The five AcmeCloud sample documents became 12 chunk hashes. Documents have no TTL, since they are the permanent source, unlike cache entries.
- **Skip if loaded, and how to rebuild:** startup checks for any key starting with `doc:` and skips seeding if one exists, so restarts don't re-embed everything (the terminal printed "documents already loaded, skipping"). To pick up changed documents, run `FT.DROPINDEX idx:docs DD` in the Redis CLI and restart: the index is recreated and the documents are loaded again.