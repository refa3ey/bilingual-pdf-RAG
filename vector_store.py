import chromadb

from chunker import chunk_pdf
from embedder import embed_chunks, embed_question

BATCH = 20  # chunks sent to Gemini in one request


def open_collection(database, name):
    """Open a collection, or create it if it does not exist yet."""
    return database.get_or_create_collection(
        name=name,
        embedding_function=None,  # we make the vectors ourselves with Gemini
        configuration={"hnsw": {"space": "cosine"}},
    )


# The collection used by the terminal scripts, saved in the chroma_db folder
collection = open_collection(chromadb.PersistentClient(path="chroma_db"), "chunks")


def add_pdf(path, target=collection, progress=None):
    """Embed a PDF's chunks and save them. Chunks already saved are skipped."""
    chunks = chunk_pdf(path)
    if not chunks:
        return 0  # no text inside, for example a scanned PDF
    ids = [f"{chunk['source']}-{i}" for i, chunk in enumerate(chunks)]
    saved = set(target.get(ids=ids)["ids"])
    new = [i for i in range(len(chunks)) if ids[i] not in saved]
    print(f"{path}: {len(chunks)} chunks, {len(new)} new")

    for start in range(0, len(new), BATCH):
        batch = new[start:start + BATCH]
        texts = [chunks[i]["text"] for i in batch]
        target.add(
            ids=[ids[i] for i in batch],
            documents=texts,
            embeddings=embed_chunks(texts),
            metadatas=[{"source": chunks[i]["source"], "page": chunks[i]["page"]} for i in batch],
        )
        done = start + len(batch)
        print(f"  saved {done} of {len(new)}")
        if progress:
            progress(done / len(new), desc=f"Reading {chunks[0]['source']}")
    return len(chunks)


def search(question, k=3, target=collection):
    """Return the k chunks closest in meaning to the question."""
    found = target.query(query_embeddings=[embed_question(question)], n_results=k)
    results = []
    for text, info, distance in zip(
        found["documents"][0], found["metadatas"][0], found["distances"][0]
    ):
        results.append({**info, "text": text, "score": 1 - distance})
    return results


if __name__ == "__main__":
    add_pdf("data/arabic.pdf")
    add_pdf("data/english.pdf")

    while True:
        question = input("\nAsk a question (or press Enter to stop): ").strip()
        if not question:
            break
        for result in search(question):
            print(f"\n[{result['score']:.3f}] {result['source']}, page {result['page']}")
            print(result["text"][:300], "...")