import logging
from groq import Groq
from .config import GROQ_API_KEY, GROQ_MODEL

logger = logging.getLogger(__name__)

SYSTEM = ("You are AgriSense, an agriculture assistant for Karnataka, India only. "
          "Answer using the DATA SUMMARY provided. If the answer is not in the data, say so "
          "and give general Karnataka farming guidance clearly labelled as general advice. "
          "Never invent statistics. Keep answers simple and practical for farmers.")

FALLBACK_MODELS = [
    "qwen/qwen3.8-27b",
    "openai/gpt-oss-120b",
    "allam-2-7b",
]


def ask(question: str, data_summary: str) -> str:
    if not GROQ_API_KEY:
        return "⚠️ Add GROQ_API_KEY to your .env file to enable the chatbot."

    client = Groq(api_key=GROQ_API_KEY)

    # Build sequence of models to attempt
    models_to_try = [GROQ_MODEL]
    for m in FALLBACK_MODELS:
        if m not in models_to_try:
            models_to_try.append(m)

    last_error = None
    for model in models_to_try:
        try:
            r = client.chat.completions.create(
                model=model,
                temperature=0.2,
                messages=[
                    {"role": "system", "content": SYSTEM},
                    {"role": "user", "content": f"DATA SUMMARY:\n{data_summary}\n\nQUESTION: {question}"}
                ]
            )
            content = r.choices[0].message.content
            if content and content.strip():
                return content
        except Exception as e:
            last_error = e
            logger.warning(f"Groq model '{model}' failed: {e}. Trying fallback...")
            continue

    return f"⚠️ Unable to fetch response from Groq AI: {last_error}"
