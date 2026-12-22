import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

load_dotenv()
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
MODEL = "gemini-embedding-001"


def embed(texts, task):
    """Turn a list of texts into vectors. If we hit the free limit, wait and retry."""
    for attempt in range(6):
        try:
            result = client.models.embed_content(
                model=MODEL,
                contents=texts,
                config=types.EmbedContentConfig(task_type=task),
            )
            return [item.values for item in result.embeddings]
        except errors.ClientError as error:
            if error.code != 429 or attempt == 5:
                raise
            print("  Free limit reached, waiting 30 seconds...")
            time.sleep(30)


def embed_chunks(texts):
    return embed(texts, "RETRIEVAL_DOCUMENT")


def embed_question(question):
    return embed([question], "RETRIEVAL_QUERY")[0]