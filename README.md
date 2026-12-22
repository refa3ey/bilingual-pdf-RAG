# bilingual-pdf-RAG
Chat with your PDFs in Arabic and English. Answers come with Page numbers. 
# Safha (صفحة): chat with your PDFs in Arabic and English

Upload a PDF, ask a question in either language, and get a short answer with the page it came from. If the answer isn't in the document, the app says so instead of guessing.

![The Safha app answering a question with the page highlighted](docs/screenshot.png)

## Results

I tested it on 30 questions about one 27-page English PDF. The answers were marked by a script, then compared with the PDF.

| Questions | Right page found | Right answer |
|---|---|---|
| 12 normal | 12/12 | 12/12 |
| 6 with spelling mistakes | 6/6 | 6/6 |
| 6 asked in Arabic about the English PDF | 6/6 | 6/6 |
| 6 with no answer in the PDF | - | 6/6 refused to guess |

This is a small test on one document, so a longer or messier PDF could score lower. All the answers are in [results.json](results.json).

## How it works

1. **Read:** take the text out of each page and keep the page number.
2. **Split:** cut each page into pieces of 150 words. Each piece repeats the last 30 words of the one before it, so a sentence cut at the edge is not lost.
3. **Embed:** turn each piece into a vector with Gemini and store it in ChromaDB.
4. **Search:** find the 5 pieces closest in meaning to the question. This is why an Arabic question can find an answer in an English PDF.
5. **Answer:** Gemini answers from those 5 pieces only and names the page.

## The hard part: Arabic PDFs

Some Arabic PDFs store the letters of a word backwards, so هضبة comes out as ةبضه and search can't find it. A PDF also stores where each letter sits on the page. I use those positions to put every word back in reading order, from right to left.

## Run it

You need Python 3.13 and a free [Gemini API key](https://aistudio.google.com/apikey).

```bash
git clone https://github.com/refa3ey/bilingual-pdf-RAG.git
cd bilingual-pdf-RAG
pip install -r requirements.txt
```

Copy `.env.example` to a new file called `.env`, put your key in it, then start the app:

```bash
python app.py
```

A sample about the Great Pyramid is included, so you can try it without uploading anything.

To repeat the test, start the app once so the sample loads, then run `python evaluate.py`.

## Files

| File | What it does |
|---|---|
| `pdf_reader.py` | Reads each page and repairs Arabic words |
| `chunker.py` | Splits pages into overlapping pieces |
| `embedder.py` | Turns text into vectors with Gemini |
| `vector_store.py` | Saves and searches the vectors in ChromaDB |
| `answerer.py` | Writes the answer using only the pieces found |
| `app.py`, `style.css` | The web page |
| `evaluate.py`, `questions.json` | The 30-question test |

## Limitations

- Scanned PDFs don't work yet, because they have no text to read.
- Some Arabic words with a joined lam and hamza still come out wrong, such as األكبر instead of الأكبر.
- Each question is answered on its own. The app doesn't remember earlier questions.
- The free Gemini plan limits how much can be read per minute, so a 27-page PDF takes about a minute.
- PDF text is sent to Google Gemini, so don't upload private files.

## Built with

Python, Google Gemini, ChromaDB, Gradio and pypdfium2.

## Credits

The sample text comes from the Wikipedia articles [Great Pyramid of Giza](https://en.wikipedia.org/wiki/Great_Pyramid_of_Giza) and [هضبة الجيزة](https://ar.wikipedia.org/wiki/هضبة_الجيزة), under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The code is under the MIT license.

Built by Bilal Alrifaee. Contact: refa3y.work@gmail.com
