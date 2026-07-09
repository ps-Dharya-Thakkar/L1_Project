"""
Core RAG building blocks: retrieve relevant knowledge-base chunks for a
query, then call the Ollama generation model with a grounded prompt.

Performance note: this module is written to minimize the number of LLM
calls per user request, since each call has real latency on small local
models. A single request now makes at most 2 generation calls:
  1. classify_and_plan() - routes intent AND (if generating test cases)
     extracts feature + categories, all in one call.
  2. one single generation call that writes ALL requested categories in
     one response (instead of one call per category).
Retrieval (embedding + vector search) is cheap/local and does not count
against this - we still retrieve separately per category for better
grounding, we just don't call the LLM separately per category anymore.
"""

import json
import ollama

from src import config
from src import vector_store

# Cap how many tokens the model is allowed to generate per call. Keeps
# response times predictable on small/CPU-bound models. Raise this if
# responses are getting cut off; lower it if things are still too slow.
MAX_OUTPUT_TOKENS = 900


def retrieve(query_text, top_k=config.TOP_K):
    """Return top_k relevant knowledge-base chunks for a query string."""
    return vector_store.query(query_text, top_k=top_k)


def _format_context(hits):
    if not hits:
        return "No relevant reference material was found in the knowledge base."
    blocks = []
    for h in hits:
        blocks.append(f"[Source: {h['source']}]\n{h['text']}")
    return "\n\n---\n\n".join(blocks)


def chat(system_prompt, user_prompt, temperature=0.3, max_tokens=MAX_OUTPUT_TOKENS):
    """Single call to the Ollama generation model."""
    response = ollama.chat(
        model=config.GENERATION_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        options={
            "temperature": temperature,
            "num_predict": max_tokens,
        },
    )
    return response["message"]["content"]


def classify_and_plan(user_query):
    """Single combined call replacing the old classify_intent() +
    classify_request() pair. Returns a dict:
      {
        "intent": "generate_test_cases" | "general_qa" | "other",
        "feature": "<short feature name>",
        "categories": ["Negative", "Security", ...]   # explicit asks only
      }
    """
    system_prompt = (
        "You are an intent router and request parser for a QA assistant. "
        "Given the user's message, respond with ONLY valid JSON (no other "
        "text, no markdown fences) with exactly these keys:\n"
        '- "intent": one of "generate_test_cases", "general_qa", "other".\n'
        '  generate_test_cases = they want test cases written for a '
        "feature/page/flow/requirement.\n"
        "  general_qa = they're asking a testing/QA/automation knowledge "
        "question (e.g. 'what is Selenium', 'explain regression testing').\n"
        "  other = greetings, small talk, unrelated to QA.\n"
        '- "feature": short name of the UI/feature being tested if intent '
        "is generate_test_cases (e.g. 'login page', 'signup form', "
        "'checkout flow'), else empty string.\n"
        '- "categories": list of test categories the user explicitly asked '
        "for (e.g. [\"Negative\", \"Security\"]) if intent is "
        "generate_test_cases, else empty list. Empty list also means "
        '"use default categories".\n\n'
        'Example: {"intent": "generate_test_cases", "feature": "login page", '
        '"categories": []}'
    )
    raw = chat(system_prompt, user_query, temperature=0.0, max_tokens=200)

    try:
        cleaned = raw.strip().strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:].strip()
        parsed = json.loads(cleaned)
        intent = parsed.get("intent", "").strip()
        if intent not in ("generate_test_cases", "general_qa", "other"):
            intent = "generate_test_cases"
        feature = (parsed.get("feature") or "").strip() or user_query
        categories = parsed.get("categories") or []
        return {"intent": intent, "feature": feature, "categories": categories}
    except Exception:
        # Safe default: treat as a test-case generation request for the
        # whole query, with default categories - this is the core use case.
        return {"intent": "generate_test_cases", "feature": user_query, "categories": []}


def answer_general_qa(user_query):
    """Handle a general QA/testing knowledge question. Retrieves from the
    knowledge base for grounding if relevant material exists, but is not
    restricted to it - falls back to the model's own QA knowledge.
    """
    hits = retrieve(user_query, top_k=3)
    relevant_hits = [h for h in hits if h.get("distance") is None or h["distance"] < 0.8]
    context = _format_context(relevant_hits) if relevant_hits else None

    system_prompt = (
        "You are a helpful, knowledgeable QA/software-testing mentor. Answer "
        "the user's question clearly and conversationally (plain text/markdown, "
        "NOT a test-case table). Keep it concise - a few short paragraphs at "
        "most. If reference context from the knowledge base is provided and "
        "relevant, use it to ground your answer. If no context is provided "
        "or it's irrelevant, answer from your own general QA/testing "
        "knowledge instead - don't say you don't have information."
    )
    user_prompt = user_query
    if context:
        user_prompt += f"\n\nRelevant knowledge-base context:\n{context}"

    answer = chat(system_prompt, user_prompt, temperature=0.4, max_tokens=500)
    sources_used = sorted({h["source"] for h in relevant_hits})
    return answer.strip(), sources_used


def answer_other(user_query):
    """Handle greetings/small talk/off-topic messages directly, no retrieval."""
    system_prompt = (
        "You are a friendly QA assistant chatbot embedded in a company tool. "
        "Respond briefly and naturally in 1-3 sentences. If the message is "
        "off-topic, gently steer the user back to what you can help with: "
        "generating test cases or answering QA/testing questions."
    )
    return chat(system_prompt, user_query, temperature=0.5, max_tokens=150).strip()


def generate_full_report(feature, categories):
    """Replaces the old per-category loop. Retrieves grounding context for
    EACH category (cheap - embedding + vector search only, no LLM), but
    makes only ONE generation call that writes all categories' test cases
    in a single response. Returns (report_markdown, sources_used).
    """
    context_blocks = []
    all_sources = set()

    for category in categories:
        hits = retrieve(f"{feature} - {category} test cases", top_k=3)
        all_sources.update(h["source"] for h in hits)
        context_blocks.append(
            f"### Context for category: {category}\n{_format_context(hits)}"
        )

    combined_context = "\n\n".join(context_blocks)
    category_list_str = "\n".join(f"- {c}" for c in categories)

    system_prompt = (
        "You are a senior QA engineer writing precise, execution-ready test "
        "cases. Use the provided reference context as grounding where "
        "relevant, but adapt it sensibly to the exact feature requested - "
        "do not copy irrelevant details. If context doesn't fully cover a "
        "category, use sound QA judgement and general testing heuristics.\n\n"
        "For EACH category listed, output a level-2 markdown header with the "
        "category name, followed by a markdown table with columns: "
        "| ID | Title | Preconditions | Steps | Test Data | Expected Result | "
        "Priority |. Generate 3-5 test cases per category (fewer is fine if "
        "the category is narrow). IDs should look like TC-<CATEGORY_ABBR>-01. "
        "Be concise in each cell - short phrases, not paragraphs. "
        "Output ONLY the headers and tables, no extra commentary."
    )
    user_prompt = (
        f"Feature: {feature}\n\n"
        f"Categories to cover:\n{category_list_str}\n\n"
        f"Reference context from the QA knowledge base:\n{combined_context}"
    )

    report_md = chat(
        system_prompt, user_prompt, temperature=0.3,
        max_tokens=MAX_OUTPUT_TOKENS * max(1, len(categories) // 2),
    )
    return report_md.strip(), sorted(all_sources)
