import chromadb

from chunker import chunk_pdf
from embedder import embed_chunks, embed_question

BATCH = 20  # chunks sent to Gemini in one request

database = chromadb.PersistentClient(path="chroma_db")  # saved in this folder
collection = database.get_or_create_collection(
    name="chunks",
    embedding_function=None,  # we make the vectors ourselves with Gemini
    configuration={"hnsw": {"space": "cosine"}},
)


def add_pdf(path):
    """Embed a PDF's chunks and save them. Chunks already saved are skipped."""
    chunks = chunk_pdf(path)
    ids = [f"{chunk['source']}-{i}" for i, chunk in enumerate(chunks)]
    saved = set(collection.get(ids=ids)["ids"])
    new = [i for i in range(len(chunks)) if ids[i] not in saved]
    print(f"{path}: {len(chunks)} chunks, {len(new)} new")

    for start in range(0, len(new), BATCH):
        batch = new[start:start + BATCH]
        texts = [chunks[i]["text"] for i in batch]
        collection.add(
            ids=[ids[i] for i in batch],
            documents=texts,
            embeddings=embed_chunks(texts),
            metadatas=[{"source": chunks[i]["source"], "page": chunks[i]["page"]} for i in batch],
        )
        print(f"  saved {start + len(batch)} of {len(new)}")


def search(question, k=3):
    """Return the k chunks closest in meaning to the question."""
    found = collection.query(query_embeddings=[embed_question(question)], n_results=k)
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