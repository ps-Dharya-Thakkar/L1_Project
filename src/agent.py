"""
Agentic orchestration layer.

Unlike a plain single-shot RAG call, this agent:
  1. Routes + parses the user's freeform request in ONE call - what kind of
     request is this, which feature, which categories (if any).
  2. Decides the full plan of test categories to cover (the user's explicit
     ask if given, otherwise a sensible default set).
  3. Retrieves grounding context per category (cheap, local, no LLM), then
     makes ONE generation call that writes test cases for every category
     at once - kept fast on small local models.
  4. Returns the final report with a visible "trace" of what the agent
     decided to do - useful to show a mentor/reviewer.
"""

from src import config
from src import rag_pipeline


def run(user_query):
    """Main agent entry point. Returns a dict with the trace and final report.

    Routes the request based on intent:
      - generate_test_cases -> plan categories, retrieve, single generation call
      - general_qa          -> a single grounded/general knowledge answer
      - other               -> direct conversational reply, no retrieval
    """
    trace = []

    # --- Step 0+1 combined: route intent AND parse feature/categories ---
    plan = rag_pipeline.classify_and_plan(user_query)
    intent = plan["intent"]
    trace.append(f"Routed intent -> '{intent}'")

    if intent == "other":
        answer = rag_pipeline.answer_other(user_query)
        return {
            "feature": None,
            "categories": [],
            "trace": trace,
            "report_markdown": answer,
        }

    if intent == "general_qa":
        answer, sources = rag_pipeline.answer_general_qa(user_query)
        trace.append(f"Answered as general QA knowledge question -> "
                      f"grounded on: {sources if sources else 'none (used general knowledge)'}")
        report = answer
        if sources:
            report += f"\n\n---\n*Grounded on knowledge-base sources: {', '.join(sources)}*"
        return {
            "feature": None,
            "categories": [],
            "trace": trace,
            "report_markdown": report,
        }

    # --- intent == "generate_test_cases" ---
    feature = plan["feature"]
    requested_categories = plan["categories"]
    trace.append(f"Parsed request -> feature: '{feature}', "
                  f"explicitly requested categories: {requested_categories or 'none (using defaults)'}")

    categories = requested_categories if requested_categories else config.DEFAULT_TEST_CATEGORIES
    trace.append(f"Plan: generate test cases for {len(categories)} categories -> {categories}")

    trace.append("Retrieving knowledge-base context per category and generating "
                  "all test cases in a single pass...")
    body_md, sources_used = rag_pipeline.generate_full_report(feature, categories)
    trace.append(f"Grounded on sources: {sources_used if sources_used else 'none found'}")

    report_lines = [f"# Test Cases: {feature.title()}\n", body_md]
    if sources_used:
        report_lines.append("\n---")
        report_lines.append(f"*Grounded on knowledge-base sources: {', '.join(sources_used)}*")

    final_report = "\n".join(report_lines)

    return {
        "feature": feature,
        "categories": categories,
        "trace": trace,
        "report_markdown": final_report,
    }
