import os

import numpy as np

from vector_store import collection

FILE = "sample.npz"  # the pyramid chunks with their vectors, ready to use


def save_sample():
    """Run once on the laptop: copy the collection into one file for GitHub."""
    data = collection.get(include=["documents", "metadatas", "embeddings"])
    np.savez_compressed(
        FILE,
        ids=np.array(data["ids"]),
        texts=np.array(data["documents"]),
        sources=np.array([info["source"] for info in data["metadatas"]]),
        pages=np.array([info["page"] for info in data["metadatas"]]),
        vectors=np.array(data["embeddings"], dtype="float32"),
    )
    print(f"Saved {len(data['ids'])} chunks to {FILE}, {os.path.getsize(FILE) / 1e6:.1f} MB")


def load_sample():
    """Run when the app starts: fill the collection if this computer has no data yet."""
    if collection.count() > 0 or not os.path.exists(FILE):
        return
    data = np.load(FILE)
    collection.add(
        ids=data["ids"].tolist(),
        documents=data["texts"].tolist(),
        embeddings=data["vectors"],
        metadatas=[
            {"source": source, "page": page}
            for source, page in zip(data["sources"].tolist(), data["pages"].tolist())
        ],
    )
    print(f"Loaded {collection.count()} sample chunks")


if __name__ == "__main__":
    save_sample()