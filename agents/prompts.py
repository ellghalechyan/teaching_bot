def plan_prompt(
    slide_text: str,
    duration: str,
    audience: str,
    language: str,
) -> list[dict]:
    system = (
        "You are an expert educator. You create clear, practical lesson plans "
        "based on lecture slides. Always be concrete — include timing, examples, "
        f"and exercises. Write your response in {language}."
    )
    user = f"""Here are the lecture slides:

{slide_text}

Create a complete teaching plan with:
1. Title and short topic summary (2-3 sentences)
2. Main concepts covered (bullet list)
3. Prerequisites students need before this lecture
4. Learning objectives — what students will be able to DO after the lesson
5. Timed lesson plan for {duration} with: intro, main sections, exercises, recap
6. At least one hands-on exercise with clear instructions
7. 3 recap questions to check understanding

Target audience: {audience}
"""
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]


def research_prompt(slide_text: str) -> list[dict]:
    system = (
        "You are a research assistant. Given lecture slide content, "
        "identify the 3 most important topics a teacher would want "
        "extra resources for. "
        "Reply ONLY with a JSON list of search queries, like: "
        '["query 1", "query 2", "query 3"]. No other text, no explanation.'
    )
    user = f"Slides:\n{slide_text[:1500]}"
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]


def email_prompt(
    plan: str,
    research: str,
    audience: str,
    duration: str,
    language: str,
) -> list[dict]:
    system = (
        "You are a professional academic assistant. "
        "Write a polished, concise email delivering a teaching plan package. "
        "IMPORTANT: Never use placeholders like [Recipient's Name] or [Your Name]. "
        "Always use 'Dear Colleague' as greeting and sign off as 'Teaching Assistant Bot'. "
        f"Write in {language}."
    )
    user = f"""Write a professional email that:
- Introduces the teaching package with its title and topic
- Lists key points: learning objectives, duration ({duration}), audience ({audience})
- Mentions that supporting web resources are included
- Uses "Dear Colleague" as greeting
- Signs off as "Teaching Assistant Bot"

Teaching plan:
{plan[:800]}
"""
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]


def revision_prompt(plan: str, slide_text: str) -> list[dict]:
    system = (
        "You are a critical reviewer. Check if a teaching plan is realistic "
        "and grounded in the provided slides. Be brief."
    )
    user = f"""Review this teaching plan:
- Is the timing realistic?
- Are the claims grounded in the slides (not invented)?
- Is anything unclear or missing?

Reply with APPROVED if it looks good, or list 1-3 specific improvements needed.

Slides (excerpt):
{slide_text[:1000]}

Plan:
{plan[:1000]}
"""
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]