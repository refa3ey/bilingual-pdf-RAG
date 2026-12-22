import os
import re
import uuid
from pathlib import Path

import chromadb
import gradio as gr
import pypdfium2 as pdfium
from google.genai import errors

from answerer import answer
from sample import load_sample
from vector_store import add_pdf, collection, open_collection

MAX_PAGES = 60  # keeps the demo inside Gemini's free limit
SAMPLE = "sample"  # the pyramid PDFs that come with the app
memory = chromadb.EphemeralClient()  # uploads: the search data lives in memory
BUSY = "Gemini's free limit was reached. Wait a minute, then ask again."

EXAMPLES = [
    "How did they move the heavy stones?",
    "كم كان ارتفاع الهرم الأكبر في الأصل؟",
    "who bilt the graet piramid",
    "Who won the World Cup in 2022?",
]

TOP = """
<div class="top">
  <div class="brand">
    <svg width="30" height="34" viewBox="0 0 30 34" aria-hidden="true">
      <path d="M2 2h18l8 8v22H2z" fill="#f6f1e3"/><path d="M20 2v8h8z" fill="#cfc7ae"/>
      <rect x="6" y="15" width="18" height="6" fill="#ffd54a"/>
      <path d="M6 26h13" stroke="#8d8873" stroke-width="2"/>
    </svg>
    <span>Safha</span><span lang="ar">صفحة</span>
  </div>
  <a href="https://github.com/refa3ey/bilingual-pdf-RAG" target="_blank">See the code</a>
</div>
<div class="hero">
  <div>
    <h1>Ask your PDF.<br>Get the page.</h1>
    <p class="lead">Upload your lecture notes or a report and ask in English or Arabic.
    Every answer shows the page it came from, so you can check it.</p>
    <p class="lead" lang="ar">ارفع ملفك واسأل بالعربية أو الإنجليزية، وستعرف رقم الصفحة مع كل إجابة.</p>
  </div>
  <div class="demo">
    <div class="asked" lang="ar" dir="rtl">كم كان ارتفاع الهرم؟</div>
    <div class="sheet">
      <p>It was built over a period of about 26 years.
      <span class="hit">Initially standing at 146.6 metres,</span> the Great Pyramid was the
      world's tallest human-made structure for more than 3,700 years.</p>
      <p class="number"><span>1</span></p>
    </div>
  </div>
</div>
"""

BOTTOM = """
<div class="made">Built by Bilal Alrifaee. Need something like this for your own documents?
<a href="mailto:refa3y.work@gmail.com">Email me</a>.<br>
Your text is sent to Google Gemini to find answers, so don't upload private files.
Sample text: Wikipedia, CC BY-SA.</div>
"""


def read_files(paths, old_name, progress=gr.Progress()):
    """Runs when the user uploads PDFs. Each upload gets its own private collection."""
    forget(old_name)
    if not paths:
        return None, "PDF files with text you can select, up to 60 pages each."
    name = f"upload-{uuid.uuid4().hex}"
    target = open_collection(memory, name)
    lines = []
    for path in paths:
        file_name = Path(path).name
        try:
            pages = len(pdfium.PdfDocument(path))
            if pages > MAX_PAGES:
                lines.append(f"**{file_name}** has {pages} pages. The limit is {MAX_PAGES}.")
                continue
            chunks = add_pdf(path, target, progress)
        except pdfium.PdfiumError:
            lines.append(f"**{file_name}** can't be opened. Check that it isn't locked or damaged.")
            continue
        except errors.APIError:
            lines.append(f"**{file_name}** wasn't read. {BUSY}")
            continue
        if chunks:
            lines.append(f"**{file_name}** is ready, {pages} pages.")
        else:
            lines.append(f"**{file_name}** has no text to read. It may be a scan.")
    if target.count() == 0:
        return None, "\n\n".join(lines)
    return name, "\n\n".join(lines)


def forget(name):
    """Delete a visitor's search data when they leave."""
    if name and name != SAMPLE:
        memory.delete_collection(name)


def highlight_pages(text):
    """Mark page references like (notes.pdf, page 3) with the highlighter."""
    return re.sub(r"\(([^()]*\.pdf[^()]*)\)", r"<mark>\1</mark>", text)


def reply(question, history, name):
    """Runs when the user sends a question. Shows it at once, then the answer."""
    question = question.strip()
    if not question:
        yield "", history, ""
        return
    history = history + [{"role": "user", "content": question}]
    if name is None:
        text = "Upload a PDF first, or click one of the sample questions."
        yield "", history + [{"role": "assistant", "content": text}], ""
        return

    yield "", history + [{"role": "assistant", "content": "Looking through the pages..."}], ""
    passages = ""
    try:
        target = collection if name == SAMPLE else open_collection(memory, name)
        text, chunks = answer(question, target=target)
        text = highlight_pages(text)
        passages = "\n\n---\n\n".join(
            f"**{c['source']}, page {c['page']}**\n\n{c['text']}" for c in chunks
        )
    except errors.APIError:
        text = BUSY
    yield "", history + [{"role": "assistant", "content": text}], passages


load_sample()

# delete_cache removes uploaded files after an hour
with gr.Blocks(title="Safha: ask your PDF", delete_cache=(3600, 3600)) as app:
    # which collection this visitor is asking
    source = gr.State(None, delete_callback=forget)
    gr.HTML(TOP)

    gr.Markdown("Try it now with a sample about the Great Pyramid", elem_id="try-title")
    with gr.Row(elem_id="examples"):
        buttons = [gr.Button(text, elem_classes="example", min_width=220) for text in EXAMPLES]

    with gr.Row():
        with gr.Column(scale=1, min_width=280):
            files = gr.File(
                label="Your PDFs", file_types=[".pdf"], file_count="multiple",
                height=210, elem_id="files",
            )
            status = gr.Markdown(
                "PDF files with text you can select, up to 60 pages each.", elem_id="status"
            )
        with gr.Column(scale=2, min_width=320):
            chat = gr.Chatbot(
                show_label=False, height=440, elem_id="chat", buttons=[],
                placeholder="Your answers appear here",
            )
            question = gr.Textbox(
                show_label=False, placeholder="Ask about your PDF", elem_id="question",
                submit_btn=True,
            )
            with gr.Accordion("Show the text behind the answer", open=False):
                passages = gr.Markdown(elem_id="passages")
    gr.HTML(BOTTOM)

    files.change(read_files, [files, source], [source, status])
    question.submit(reply, [question, chat, source], [question, chat, passages])
    for button in buttons:
        button.click(
            lambda text: (SAMPLE, text), button, [source, question]
        ).then(reply, [question, chat, source], [question, chat, passages])


if __name__ == "__main__":
    port = os.environ.get("PORT")  # set by Render when the app is online
    app.launch(
        css_paths="style.css",
        max_file_size="20mb",
        inbrowser=port is None,
        server_name="0.0.0.0" if port else "127.0.0.1",
        server_port=int(port) if port else None,
    )