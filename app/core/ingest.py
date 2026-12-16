import asyncio
from pathlib import Path
from app.config import settings
from app.core.embedding import embedding_model

def load_documents() -> dict[str, str]:
    docs = {}
    # TODO 1: Find all .txt files, read them, and store them in a dictionary
    # Path(settings.DOCS_DIR).glob("*.txt") finds all text files in our docs folder.
    for path in sorted(Path(settings.DOCS_DIR).glob("*.txt")):
        # path.stem gets the file name without the ".txt" extension (e.g., "refunds")
        docs[path.stem] = path.read_text(encoding="utf-8")
    return docs

def chunk_words(text: str, size: int, overlap: int) -> list[str]:
    # TODO 2: Split long text into overlapping chunks
    if overlap >= size:
        raise ValueError("overlap must be smaller than size")
    
    words = text.split()
    chunks = []
    
    if not words:
        return chunks
        
    step = size - overlap
    for i in range(0, len(words), step):
        # Grab a slice of 'size' words and join them with spaces
        chunk = " ".join(words[i:i + size])
        chunks.append(chunk)
        # If we've reached the end of the words, stop chunking
        if i + size >= len(words):
            break
            
    return chunks

async def has_documents(client) -> bool:
    # scan_iter looks through the database. If it finds even ONE key that starts 
    # with our document prefix (e.g., "doc:"), it returns True.
    async for _ in client.scan_iter(match=f"{settings.DOC_PREFIX}*", count=100):
        return True
    return False

async def seed_documents(client) -> int:
    # 1. Check if we already did the work
    if await has_documents(client):
        print("documents already loaded, skipping")
        return 0

    # 2. Load and chunk the text
    docs = load_documents()
    items = []   # will hold tuples of: (source_name, chunk_number, chunk_text)
    
    for source, text in docs.items():
        for n, chunk in enumerate(chunk_words(text, settings.CHUNK_SIZE, settings.CHUNK_OVERLAP)):
            items.append((source, n, chunk))
            
    if not items:
        print("no documents found in", settings.DOCS_DIR)
        return 0

    # 3. Batch Embed: Convert all chunks to AI math at exactly the same time.
    # We use asyncio.to_thread so this heavy math doesn't freeze the web server.
    vectors = await asyncio.to_thread(embedding_model.embed_many, [c for _, _, c in items])
    
    # 4. Save to Redis using a Pipeline
    pipe = client.pipeline(transaction=False)
    
    for (source, n, chunk), vec in zip(items, vectors):
        # TODO 3: Queue up the save commands in the pipeline
        pipe.hset(
            f"{settings.DOC_PREFIX}{source}:{n}",
            mapping={
                "content": chunk,
                "source": source,
                "chunk": n,
                "embedding": embedding_model.to_bytes(vec)
            }
        )
        
    # Fire all the queued commands to Redis in one single network trip
    await pipe.execute()
    
    print(f"loaded {len(items)} chunks from {len(docs)} documents")
    return len(items)