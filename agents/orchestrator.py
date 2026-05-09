import json
from tools.slides import extract_text, truncate
from tools.web_search import search, format_results
from agents.prompts import plan_prompt, research_prompt, email_prompt, revision_prompt
from llm_backend import generate


sessions: dict = {}


def get_session(user_id: int) -> dict:
    if user_id not in sessions:
        sessions[user_id] = {
            "uploaded_file": None,
            "slide_text": None,
            "summary": None,
            "concept_map": None,
            "plan": None,
            "research": None,
            "email_draft": None,
            "recipient_email": None,
            "duration": None,
            "audience": None,
            "language": "English",
            "status": "waiting",
        }
    return sessions[user_id]


def reset_session(user_id: int):
    if user_id in sessions:
        del sessions[user_id]


def format_status(user_id: int) -> str:
    s = get_session(user_id)
    return (
        f"📋 Status\n"
        f"• File uploaded: {'✅ ' + s['uploaded_file'] if s['uploaded_file'] else '❌'}\n"
        f"• Slides parsed: {'✅' if s['slide_text'] else '❌'}\n"
        f"• Summary: {'✅' if s.get('summary') else '❌'}\n"
        f"• Concept map: {'✅' if s.get('concept_map') else '❌'}\n"
        f"• Plan generated: {'✅' if s['plan'] else '❌'}\n"
        f"• Research done: {'✅' if s['research'] else '❌'}\n"
        f"• Email draft: {'✅' if s['email_draft'] else '❌'}\n"
        f"• Recipient: {s['recipient_email'] or 'not set'}\n"
        f"• Current step: {s['status']}"
    )


async def run_plan(user_id: int, send_message) -> str:
    session = get_session(user_id)

    # Step 1: Parse slides
    session["status"] = "parsing slides"
    await send_message("📄 Reading your slides...")
    try:
        raw_text = extract_text(session["uploaded_file"])
        session["slide_text"] = truncate(raw_text, max_chars=2000)
    except Exception as e:
        raise ValueError(f"Could not read slides: {e}")

    # Step 1b: Summarize slides
    session["status"] = "summarizing slides"
    await send_message("📝 Summarizing slide content...")
    summary_messages = [
        {
            "role": "system",
            "content": "You are a helpful assistant. Summarize lecture slides briefly.",
        },
        {
            "role": "user",
            "content": f"Summarize these slides in 3-4 sentences:\n\n{session['slide_text'][:1000]}",
        },
    ]
    summary = generate(summary_messages, temperature=0.3, max_tokens=200)
    session["summary"] = summary
    await send_message(f"📋 Slide summary:\n\n{summary}")

    # Step 2: Concept map
    session["status"] = "building concept map"
    await send_message("🗺 Building concept map...")
    concept_messages = [
        {
            "role": "system",
            "content": "You are an expert educator. Be concise.",
        },
        {
            "role": "user",
            "content": (
                f"From these slides list:\n"
                f"1. Main concepts (max 5)\n"
                f"2. Prerequisites students need\n\n"
                f"Slides:\n{session['slide_text'][:1000]}"
            ),
        },
    ]
    concept_map = generate(concept_messages, temperature=0.3, max_tokens=300)
    session["concept_map"] = concept_map
    await send_message(f"🗺 Concept Map:\n\n{concept_map}")

    session["status"] = "generating plan"
    await send_message("🧠 Generating teaching plan... (this takes several minutes)")
    messages = plan_prompt(
        slide_text=session["slide_text"],
        duration=session["duration"],
        audience=session["audience"],
        language=session["language"],
    )
    plan = generate(messages, temperature=0.7, max_tokens=1000)
    session["plan"] = plan

    session["status"] = "reviewing plan"
    await send_message("🔍 Reviewing plan quality...")
    review_messages = revision_prompt(
        plan=plan,
        slide_text=session["slide_text"],
    )
    review = generate(review_messages, temperature=0.3, max_tokens=200)

    if "APPROVED" not in review.upper():
        await send_message(f"⚠️ Reviewer note: {review}\n\nContinuing anyway...")

    return plan


async def run_research(user_id: int, send_message) -> str:
    session = get_session(user_id)

    if not session.get("slide_text"):
        raise ValueError("No slides parsed yet. Run /plan first.")

    session["status"] = "researching"
    await send_message("🔎 Finding search queries...")

    messages = research_prompt(slide_text=session["slide_text"])
    raw = generate(messages, temperature=0.3, max_tokens=200)

    try:
        cleaned = raw.strip().strip("```json").strip("```").strip()
        queries = json.loads(cleaned)
        if not isinstance(queries, list):
            queries = [raw]
    except json.JSONDecodeError:
        queries = [session["slide_text"].split("\n")[1]]

    await send_message(f"🔎 Searching for: {', '.join(queries[:3])}")

    all_results = []
    for query in queries[:3]:
        results = search(query, num_results=1)
        all_results.extend(results)

    seen = set()
    unique = []
    for r in all_results:
        if r["url"] not in seen:
            seen.add(r["url"])
            unique.append(r)

    formatted = format_results(unique[:3])
    session["research"] = formatted
    return formatted


async def run_email_draft(user_id: int, send_message) -> str:
    session = get_session(user_id)

    if not session.get("plan"):
        raise ValueError("No plan yet. Run /plan first.")

    session["status"] = "drafting email"
    await send_message("✉️ Drafting email...")

    plan_lines = session["plan"].split("\n")
    plan_summary = "\n".join(plan_lines[:5])

    messages = email_prompt(
        plan=plan_summary,
        research=session.get("research", "No resources found."),
        audience=session["audience"],
        duration=session["duration"],
        language=session["language"],
    )
    draft = generate(messages, temperature=0.5, max_tokens=400)
    session["email_draft"] = draft
    session["status"] = "awaiting confirmation"

    return draft