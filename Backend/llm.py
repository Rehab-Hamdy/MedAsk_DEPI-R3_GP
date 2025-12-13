# import os
# from typing import List, Tuple, Optional
# import re
# import json

# # =========================================================
# # LLM Provider Configuration
# # =========================================================

# LLM_PROVIDER = os.getenv("LLM_PROVIDER", "groq").lower()

# try:
#     import google.generativeai as genai
#     GEMINI_AVAILABLE = True
# except ImportError:
#     GEMINI_AVAILABLE = False

# try:
#     from groq import Groq
#     GROQ_AVAILABLE = True
# except ImportError:
#     GROQ_AVAILABLE = False

# try:
#     import requests
#     REQUESTS_AVAILABLE = True
# except ImportError:
#     REQUESTS_AVAILABLE = False

# GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
# GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
# OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.1")
# OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")


# def get_llm_model():
#     if LLM_PROVIDER == "gemini":
#         if not GEMINI_AVAILABLE:
#             raise RuntimeError("google-generativeai not installed")
#         api_key = os.getenv("GEMINI_API_KEY")
#         if not api_key:
#             raise RuntimeError("GEMINI_API_KEY is not set")
#         genai.configure(api_key=api_key)
#         return ("gemini", genai.GenerativeModel(GEMINI_MODEL))

#     elif LLM_PROVIDER == "groq":
#         if not GROQ_AVAILABLE:
#             raise RuntimeError("groq not installed")
#         api_key = os.getenv("GROQ_API_KEY")
#         if not api_key:
#             raise RuntimeError("GROQ_API_KEY is not set")
#         return ("groq", Groq(api_key=api_key))

#     elif LLM_PROVIDER == "ollama":
#         if not REQUESTS_AVAILABLE:
#             raise RuntimeError("requests not installed")
#         return ("ollama", None)

#     else:
#         raise RuntimeError(f"Unknown LLM_PROVIDER: {LLM_PROVIDER}")


# def generate_text(prompt: str) -> str:
#     provider, model = get_llm_model()

#     if provider == "gemini":
#         r = model.generate_content(prompt)
#         return (getattr(r, "text", "") or "").strip()

#     elif provider == "groq":
#         r = model.chat.completions.create(
#             model=GROQ_MODEL,
#             messages=[{"role": "user", "content": prompt}],
#             temperature=0.2,
#         )
#         return r.choices[0].message.content.strip()

#     elif provider == "ollama":
#         r = requests.post(
#             f"{OLLAMA_URL}/api/generate",
#             json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": False},
#             timeout=60
#         )
#         r.raise_for_status()
#         return r.json().get("response", "").strip()

#     return ""


# # =========================================================
# # SYSTEM RULES
# # =========================================================

# SYSTEM_RULES = """
# You are a retrieval-augmented assistant.

# - Answer ONLY using the provided context snippets.
# - If the answer is not present in the context, say you don't know.
# - Do NOT add external knowledge.
# - Keep answers concise.
# """


# def make_prompt(
#     question: str,
#     context_snippets: List[str],
#     chat_history: Optional[List[Tuple[str, str]]] = None
# ) -> str:
#     ctx_joined = "\n\n---\n\n".join(context_snippets) if context_snippets else "(no context)"

#     history_block = ""
#     if chat_history:
#         history_block = "\n".join(
#             f"{'User' if r=='user' else 'Assistant'}: {t}"
#             for r, t in chat_history
#         )

#     return f"""{SYSTEM_RULES}

# Conversation history:
# {history_block}

# Question:
# {question}

# Context snippets:
# {ctx_joined}

# Answer:
# """


# # =========================================================
# # QUERY REWRITER
# # =========================================================

# REWRITE_RULES = """
# Rewrite the question to be standalone.
# Resolve pronouns using the conversation.
# Do not add new facts.
# Return only the rewritten question.
# """

# def rewrite_query_with_history(
#     latest_user_question: str,
#     chat_history: Optional[List[Tuple[str, str]]]
# ) -> str:
#     history_txt = ""
#     if chat_history:
#         history_txt = "\n".join(
#             f"{'User' if r=='user' else 'Assistant'}: {t}"
#             for r, t in chat_history
#         )

#     prompt = f"""{REWRITE_RULES}

# Conversation:
# {history_txt}

# Question:
# {latest_user_question}

# Rewritten:
# """
#     try:
#         out = generate_text(prompt)
#         return out or latest_user_question
#     except Exception:
#         return latest_user_question


# # =========================================================
# # CLASSIFIER (SAFE)
# # =========================================================

# def classify_message_llm(user_msg: str) -> dict:
#     is_ar = bool(re.search(r'[\u0600-\u06FF]', user_msg or ""))
#     return {
#         "intent": "needs_answer",
#         "reply": "",
#         "lang": "ar" if is_ar else "en"
#     }


# # =========================================================
# # ANSWERABILITY JUDGE
# # =========================================================

# JUDGE_RULES = """
# If the answer is clearly supported by the context, return:
# {"status":"answerable"}

# Otherwise return:
# {"status":"unknown"}

# JSON only.
# """

# def _extract_json_maybe(s: str) -> str:
#     m = re.search(r'\{.*\}', s, flags=re.DOTALL)
#     return m.group(0) if m else ""


# def judge_answer_llm(user_msg: str, context_snippets: List[str], draft_answer: str) -> dict:
#     prompt = f"""{JUDGE_RULES}

# Question:
# {user_msg}

# Context:
# {context_snippets}

# Answer:
# {draft_answer}

# JSON:
# """
#     try:
#         out = generate_text(prompt)
#         out = _extract_json_maybe(out)
#         obj = json.loads(out)
#         if obj.get("status") in ("answerable", "unknown"):
#             return obj
#     except Exception:
#         pass

#     return {"status": "unknown", "reply_if_unknown": ""}


# # =========================================================
# # UNKNOWN REPLY
# # =========================================================

# def make_unknown_reply_llm(user_msg: str) -> str:
#     is_ar = bool(re.search(r'[\u0600-\u06FF]', user_msg or ""))
#     return (
#         "لا أملك معلومات كافية حول هذا الموضوع في قاعدة المعرفة."
#         if is_ar
#         else "I don’t know. The information is not available in the knowledge base."
#     )


# # =========================================================
# # FINAL SAFE RAG (WITH CHAT HISTORY)
# # =========================================================

# def safe_rag_answer_with_history(
#     question: str,
#     context_snippets: List[str],
#     sources: List[str],
#     chat_history: Optional[List[Tuple[str, str]]] = None
# ) -> str:
#     # 1️⃣ Rewrite question using history (fix pronouns)
#     standalone_q = rewrite_query_with_history(question, chat_history)

#     # 2️⃣ No context → stop
#     if not context_snippets:
#         return make_unknown_reply_llm(question)

#     # 3️⃣ Generate answer
#     draft = generate_text(
#         make_prompt(standalone_q, context_snippets, chat_history)
#     )

#     # 4️⃣ Judge grounding
#     judge = judge_answer_llm(standalone_q, context_snippets, draft)
#     if judge.get("status") != "answerable":
#         return make_unknown_reply_llm(question)

#     # 5️⃣ Append sources safely
#     src_block = "\n".join(f"- {s}" for s in sources)
#     return f"""{draft}

# Sources:
# {src_block}
# """


import os
from typing import List, Tuple, Optional
import re
import json

# =========================================================
# LLM Provider Configuration
# =========================================================

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "groq").lower()

try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

try:
    from groq import Groq
    GROQ_AVAILABLE = True
except ImportError:
    GROQ_AVAILABLE = False

try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.1")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")


def get_llm_model():
    if LLM_PROVIDER == "gemini":
        if not GEMINI_AVAILABLE:
            raise RuntimeError("google-generativeai not installed")
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY is not set")
        genai.configure(api_key=api_key)
        return ("gemini", genai.GenerativeModel(GEMINI_MODEL))

    elif LLM_PROVIDER == "groq":
        if not GROQ_AVAILABLE:
            raise RuntimeError("groq not installed")
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise RuntimeError("GROQ_API_KEY is not set")
        return ("groq", Groq(api_key=api_key))

    elif LLM_PROVIDER == "ollama":
        if not REQUESTS_AVAILABLE:
            raise RuntimeError("requests not installed")
        return ("ollama", None)

    else:
        raise RuntimeError(f"Unknown LLM_PROVIDER: {LLM_PROVIDER}")


def generate_text(prompt: str) -> str:
    provider, model = get_llm_model()

    if provider == "gemini":
        r = model.generate_content(prompt)
        return (getattr(r, "text", "") or "").strip()

    elif provider == "groq":
        r = model.chat.completions.create(
            model=GROQ_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
        )
        return r.choices[0].message.content.strip()

    elif provider == "ollama":
        r = requests.post(
            f"{OLLAMA_URL}/api/generate",
            json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": False},
            timeout=60
        )
        r.raise_for_status()
        return r.json().get("response", "").strip()

    return ""


# =========================================================
# SYSTEM RULES (STRICT RAG MODE)
# =========================================================

SYSTEM_RULES = """
You are a retrieval-augmented assistant.

- Answer ONLY using the provided context snippets.
- If the answer is not present in the context, say you don't know.
- Do NOT add external knowledge.
- Keep answers concise.
"""


def make_prompt(
    question: str,
    context_snippets: List[str],
    chat_history: Optional[List[Tuple[str, str]]] = None
) -> str:
    ctx_joined = "\n\n---\n\n".join(context_snippets) if context_snippets else "(no context)"

    history_block = ""
    if chat_history:
        history_block = "\n".join(
            f"{'User' if r=='user' else 'Assistant'}: {t}"
            for r, t in chat_history
        )

    return f"""{SYSTEM_RULES}

Conversation history:
{history_block}

Question:
{question}

Context snippets:
{ctx_joined}

Answer:
"""


# =========================================================
# QUERY REWRITER
# =========================================================

REWRITE_RULES = """
Rewrite the question to be standalone.
Resolve pronouns using the conversation.
Do not add new facts.
Return only the rewritten question.
"""


def rewrite_query_with_history(
    latest_user_question: str,
    chat_history: Optional[List[Tuple[str, str]]]
) -> str:
    history_txt = ""
    if chat_history:
        history_txt = "\n".join(
            f"{'User' if r=='user' else 'Assistant'}: {t}"
            for r, t in chat_history
        )

    prompt = f"""{REWRITE_RULES}

Conversation:
{history_txt}

Question:
{latest_user_question}

Rewritten:
"""
    try:
        out = generate_text(prompt)
        return out or latest_user_question
    except Exception:
        return latest_user_question


# =========================================================
# CLASSIFIER (LANG ONLY, SAFE)
# =========================================================

def classify_message_llm(user_msg: str) -> dict:
    is_ar = bool(re.search(r'[\u0600-\u06FF]', user_msg or ""))
    return {
        "intent": "auto",
        "lang": "ar" if is_ar else "en"
    }


# =========================================================
# ANSWERABILITY JUDGE
# =========================================================

JUDGE_RULES = """
If the answer is clearly supported by the context, return:
{"status":"answerable"}

Otherwise return:
{"status":"unknown"}

JSON only.
"""


def _extract_json_maybe(s: str) -> str:
    m = re.search(r'\{.*\}', s, flags=re.DOTALL)
    return m.group(0) if m else ""


def judge_answer_llm(user_msg: str, context_snippets: List[str], draft_answer: str) -> dict:
    prompt = f"""{JUDGE_RULES}

Question:
{user_msg}

Context:
{context_snippets}

Answer:
{draft_answer}

JSON:
"""
    try:
        out = generate_text(prompt)
        out = _extract_json_maybe(out)
        obj = json.loads(out)
        if obj.get("status") in ("answerable", "unknown"):
            return obj
    except Exception:
        pass

    return {"status": "unknown"}


# =========================================================
# UNKNOWN REPLY
# =========================================================

def make_unknown_reply_llm(user_msg: str) -> str:
    is_ar = bool(re.search(r'[\u0600-\u06FF]', user_msg or ""))
    return (
        "لا أملك معلومات كافية حول هذا الموضوع في قاعدة المعرفة."
        if is_ar
        else "I don’t know. The information is not available in the knowledge base."
    )


# =========================================================
# FINAL SAFE RAG (WITH CHAT HISTORY)
# =========================================================

def safe_rag_answer_with_history(
    question: str,
    context_snippets: List[str],
    sources: List[str],
    chat_history: Optional[List[Tuple[str, str]]] = None
) -> str:

    # 🔹 If no context at all, allow LLM to respond freely (greetings, small talk)
    if not context_snippets:
        return generate_text(question)

    # 1️⃣ Rewrite question using history
    standalone_q = rewrite_query_with_history(question, chat_history)

    # 2️⃣ Generate answer using RAG prompt
    draft = generate_text(
        make_prompt(standalone_q, context_snippets, chat_history)
    )

    # 3️⃣ Judge grounding
    judge = judge_answer_llm(standalone_q, context_snippets, draft)
    if judge.get("status") != "answerable":
        return make_unknown_reply_llm(question)

    # 4️⃣ Append sources
    src_block = "\n".join(f"- {s}" for s in sources)
    return f"""{draft}

Sources:
{src_block}
"""
