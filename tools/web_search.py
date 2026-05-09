import os
from dotenv import load_dotenv
from serpapi import GoogleSearch

load_dotenv()

SERPAPI_KEY = os.getenv("SERPAPI_KEY", "")


def search(query: str, num_results: int = 3) -> list[dict]:
    if not SERPAPI_KEY:
        return [{
            "title": "Web search not configured",
            "url": "",
            "snippet": "Set SERPAPI_KEY in your .env file.",
        }]

    try:
        params = {
            "q": query,
            "api_key": SERPAPI_KEY,
            "num": num_results,
            "engine": "google",
        }
        results = GoogleSearch(params).get_dict()
    except Exception as e:
        return [{"title": "Search failed", "url": "", "snippet": str(e)}]

    output = []
    for item in results.get("organic_results", [])[:num_results]:
        output.append({
            "title": item.get("title", "No title"),
            "url": item.get("link", ""),
            "snippet": item.get("snippet", "No description."),
        })

    return output


def format_results(results: list[dict]) -> str:
    if not results:
        return "No results found."

    lines = []
    for i, r in enumerate(results, 1):
        lines.append(f"{i}. *{r['title']}*")
        if r["url"]:
            lines.append(f"   🔗 {r['url']}")
        lines.append(f"   {r['snippet']}")
        lines.append("")
    return "\n".join(lines)