from pdf_reader import read_pdf

CHUNK_SIZE = 150  # words in each chunk
OVERLAP = 30      # words repeated from the previous chunk


def chunk_page(page, size=CHUNK_SIZE, overlap=OVERLAP):
    """Cut one page into overlapping chunks. Each chunk keeps its page number."""
    words = page["text"].split()
    chunks = []
    start = 0
    while start < len(words):
        text = " ".join(words[start:start + size])
        chunks.append({"source": page["source"], "page": page["page"], "text": text})
        if start + size >= len(words):  # we reached the end of the page
            break
        start += size - overlap
    return chunks


def chunk_pdf(path):
    """Read a PDF and return all its chunks."""
    chunks = []
    for page in read_pdf(path):
        chunks.extend(chunk_page(page))
    return chunks


if __name__ == "__main__":
    for name in ["arabic", "english"]:
        chunks = chunk_pdf(f"data/{name}.pdf")
        print(f"{name}: {len(chunks)} chunks")

    print("\nFirst two chunks of the English PDF:")
    for chunk in chunks[:2]:
        print(f"\n--- page {chunk['page']}, {len(chunk['text'].split())} words ---")
        print(chunk["text"])