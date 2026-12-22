import uuid
from pathlib import Path

import chromadb
import gradio as gr
import pypdfium2 as pdfium
from google.genai import errors

from answerer import answer
from vector_store import add_pdf, open_collection

MAX_PAGES = 60  # keeps the demo inside Gemini's free limit
memory = chromadb.EphemeralClient()  # the search data lives in memory, not in chroma_db

BUSY = "Gemini's free limit was reached. Please wait a minute and try again."
CSS = """
#intro p, #chat p, #chat li, #question textarea, #passages p {
    unicode-bidi: plaintext; text-align: start;   /* Arabic goes right to left */
}
"""


def read_files(paths, progress=gr.Progress()):
    """Runs when the user uploads PDFs. Each upload gets its own private collection."""
    if not paths:
        return None, "Upload a PDF to start."
    name = f"upload-{uuid.uuid4().hex}"
    target = open_collection(memory, name)
    lines = []
    for path in paths:
        file_name = Path(path).name
        try:
            pages = len(pdfium.PdfDocument(path))
            if pages > MAX_PAGES:
                lines.append(f"❌ **{file_name}** has {pages} pages. The limit is {MAX_PAGES}.")
                continue
            chunks = add_pdf(path, target, progress)
        except pdfium.PdfiumError:
            lines.append(f"❌ **{file_name}** could not be opened. Is it locked or damaged?")
            continue
        except errors.APIError:
            lines.append(f"❌ **{file_name}**: {BUSY}")
            continue
        if chunks:
            lines.append(f"✅ **{file_name}**: {pages} pages ready")
        else:
            lines.append(f"❌ **{file_name}** has no text. It may be a scanned picture.")
    if target.count() == 0:
        return None, "\n\n".join(lines)
    return name, "\n\n".join(lines) + "\n\nAsk your question."


def reply(question, history, name):
    """Runs when the user sends a question."""
    question = question.strip()
    if not question:
        return "", history, ""
    passages = ""
    if name is None:
        text = "Please upload a PDF first."
    else:
        try:
            text, chunks = answer(question, target=open_collection(memory, name))
            passages = "\n\n---\n\n".join(
                f"**{c['source']}, page {c['page']}**\n\n{c['text']}" for c in chunks
            )
        except errors.APIError:
            text = BUSY
    history = history + [
        {"role": "user", "content": question},
        {"role": "assistant", "content": text},
    ]
    return "", history, passages


with gr.Blocks(title="Bilingual PDF Chat") as app:
    collection_name = gr.State(None)
    gr.Markdown(
        "# Chat with your PDFs\n"
        "Ask in English or Arabic. Every answer names the page it came from.\n\n"
        "اسأل بالعربية أو الإنجليزية، وكل إجابة تذكر رقم الصفحة.",
        elem_id="intro",
    )
    with gr.Row():
        with gr.Column(scale=1):
            files = gr.File(label="Your PDFs", file_types=[".pdf"], file_count="multiple")
            status = gr.Markdown("Upload a PDF to start.")
        with gr.Column(scale=2):
            chat = gr.Chatbot(label="Chat", height=460, elem_id="chat")
            question = gr.Textbox(
                label="Your question", placeholder="Ask something about your PDF",
                elem_id="question", submit_btn=True,
            )
            with gr.Accordion("Show the text it used", open=False):
                passages = gr.Markdown(elem_id="passages")

    files.change(read_files, files, [collection_name, status])
    question.submit(reply, [question, chat, collection_name], [question, chat, passages])


if __name__ == "__main__":
    app.launch(inbrowser=True, css=CSS, theme=gr.themes.Soft(
        primary_hue="teal", font=[gr.themes.GoogleFont("IBM Plex Sans Arabic"), "sans-serif"],
    ))