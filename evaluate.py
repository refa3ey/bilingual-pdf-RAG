import json
import re
import time

from google.genai import errors

from answerer import answer

WAIT = 5  # seconds between questions, to stay inside the free limit
NOT_FOUND = [
    "could not find", "couldn't find", "cannot find", "not find", "no information",
    "do not contain", "does not contain", "not mentioned",
    "لم أجد", "لم أتمكن", "لا تحتوي", "لا يوجد", "لا توجد", "غير موجود",
]


def clean(text):
    """Make answers easy to compare: 1,224 -> 1224 and Arabic digits -> 0-9."""
    text = text.lower().translate(str.maketrans("٠١٢٣٤٥٦٧٨٩٫٬", "0123456789.,"))
    return re.sub(r"(?<=\d),(?=\d{3})", "", text)


def ask(question):
    """Ask the app. If the free limit is reached or Gemini is busy, wait and retry."""
    for attempt in range(6):
        try:
            return answer(question)
        except errors.APIError as error:
            if error.code not in (429, 500, 503) or attempt == 5:
                raise
            print("  Gemini is busy or the limit is reached, waiting 30 seconds...")
            time.sleep(30)


def check(item, text, chunks):
    """Return (right page found?, answer correct?) for one question."""
    text = clean(text)
    if item["kind"] == "not in pdf":
        return None, any(phrase in text for phrase in NOT_FOUND)
    page_ok = any(c["source"] == "english.pdf" and c["page"] in item["pages"] for c in chunks)
    # every group needs at least one of its words in the answer
    answer_ok = all(any(word in text for word in group) for group in item["expect"])
    return page_ok, answer_ok


if __name__ == "__main__":
    with open("questions.json", encoding="utf-8") as f:
        questions = json.load(f)

    results = []
    for number, item in enumerate(questions, start=1):
        text, chunks = ask(item["question"])
        page_ok, answer_ok = check(item, text, chunks)
        results.append({
            "kind": item["kind"], "question": item["question"], "answer": text,
            "pages_found": [f"{c['source']} p.{c['page']}" for c in chunks],
            "page_ok": page_ok, "answer_ok": answer_ok,
        })
        with open("results.json", "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        print(f"{number}/{len(questions)}  {item['kind']:<11} "
              f"page: {'-' if page_ok is None else 'OK' if page_ok else 'WRONG':<6} "
              f"answer: {'OK' if answer_ok else 'WRONG'}")
        time.sleep(WAIT)

    print(f"\n{'Kind':<12}{'Right page':>12}{'Right answer':>14}")
    for kind in ["normal", "typos", "arabic", "not in pdf"]:
        group = [r for r in results if r["kind"] == kind]
        answers = sum(r["answer_ok"] for r in group)
        pages = "-" if kind == "not in pdf" else f"{sum(r['page_ok'] for r in group)}/{len(group)}"
        print(f"{kind:<12}{pages:>12}{f'{answers}/{len(group)}':>14}")