import re
import unicodedata
from pathlib import Path

import pypdfium2 as pdfium
import pypdfium2.raw as pdfium_c

ARABIC = re.compile(r"[\u0600-\u06FF]")
MARKS = re.compile(r"[\u064B-\u0652\u0640]")  # tashkeel and tatweel
LEFT_TO_RIGHT = re.compile(
    r"[A-Za-z0-9\u0660-\u0669]+(?:[.,][A-Za-z0-9\u0660-\u0669]+)*"
)  # numbers and English
ALEFS = "اأإآ"


def fix_lam_alef(letters):
    """Lam + alef can be drawn as one shape. Then both letters share the same
    position, and the PDF may list them in the wrong order. Lam comes first."""
    positions = [x for char, x in letters]
    for i in range(len(letters) - 1):
        char, x = letters[i]
        next_char, next_x = letters[i + 1]
        if char in ALEFS and next_char == "ل" and x == next_x and positions.count(x) == 2:
            letters[i], letters[i + 1] = letters[i + 1], letters[i]
    return letters


def fix_word(letters):
    """letters = [(character, x position)]. Return the word in reading order."""
    word = "".join(char for char, x in letters)
    if ARABIC.search(word):
        # Arabic is read right to left, so the biggest x comes first
        letters = sorted(letters, key=lambda item: -item[1])
        letters = fix_lam_alef(letters)
        word = "".join(char for char, x in letters)
        # Numbers inside Arabic are still read left to right, so flip them back
        word = LEFT_TO_RIGHT.sub(lambda match: match.group()[::-1], word)
    return word


def read_page(page):
    """Read one page letter by letter and rebuild each word."""
    textpage = page.get_textpage()
    result, letters = [], []
    for i in range(textpage.count_chars()):
        char = chr(pdfium_c.FPDFText_GetUnicode(textpage, i))
        if char.isspace():
            result.append(fix_word(letters))
            result.append("\n" if char in "\r\n" else " ")
            letters = []
        else:
            left, bottom, right, top = textpage.get_charbox(i)
            letters.append((char, right))
    result.append(fix_word(letters))

    text = unicodedata.normalize("NFKC", "".join(result))
    text = MARKS.sub("", text)
    return re.sub(r"\n+", "\n", text).strip()


def read_pdf(path):
    """Return one dictionary per page: file name, page number and text."""
    pages = []
    for number, page in enumerate(pdfium.PdfDocument(path), start=1):
        pages.append({"source": Path(path).name, "page": number, "text": read_page(page)})
    return pages


if __name__ == "__main__":
    Path("output").mkdir(exist_ok=True)
    for name in ["arabic", "english"]:
        pages = read_pdf(f"data/{name}.pdf")
        letters = sum(len(p["text"]) for p in pages)
        print(f"{name}: {len(pages)} pages, {letters} characters")

        with open(f"output/{name}.txt", "w", encoding="utf-8") as f:
            for p in pages:
                f.write(f"\n===== PAGE {p['page']} =====\n{p['text']}\n")