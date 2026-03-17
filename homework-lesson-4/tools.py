import logging
import os
from typing import Any

import trafilatura
from ddgs import DDGS

from config import Settings

settings = Settings()
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Tool functions (plain Python — без @tool декоратора LangChain)
# ---------------------------------------------------------------------------


def web_search(query: str) -> str:
    """Search the internet for information using DuckDuckGo."""
    logger.info("web_search: query='%s'", query)
    try:
        results = DDGS().text(query, max_results=settings.max_search_results)
        if not results:
            logger.warning("web_search: no results for query='%s'", query)
            return f"No results found for query: {query}"

        logger.info("web_search: got %d results", len(results))
        lines = []
        for i, r in enumerate(results, 1):
            lines.append(f"{i}. {r.get('title', 'No title')}")
            lines.append(f"   URL: {r.get('href', '')}")
            lines.append(f"   {r.get('body', '')}")
            lines.append("")

        output = "\n".join(lines)
        logger.debug("web_search: result:\n%s", output)
        return output
    except Exception as e:
        logger.error("web_search: error for query='%s': %s", query, e)
        return f"Search error: {e}"


def read_url(url: str) -> str:
    """Fetch and return the full text content of a webpage."""
    logger.info("read_url: fetching %s", url)
    try:
        downloaded = trafilatura.fetch_url(url)
        if downloaded is None:
            logger.warning("read_url: could not fetch %s", url)
            return f"Error: could not fetch URL: {url}"

        text = trafilatura.extract(downloaded)
        if not text:
            logger.warning("read_url: no readable content at %s", url)
            return f"Error: no readable content found at {url}"

        original_len = len(text)
        if original_len > settings.max_url_content_length:
            text = text[: settings.max_url_content_length] + "\n\n[... content truncated ...]"
            logger.warning(
                "read_url: content truncated from %d to %d chars (%s)",
                original_len,
                settings.max_url_content_length,
                url,
            )
        else:
            logger.info("read_url: extracted %d chars from %s", original_len, url)

        logger.debug("read_url: content preview: %s...", text[:200])
        return text
    except Exception as e:
        logger.error("read_url: error fetching %s: %s", url, e)
        return f"Error reading URL {url}: {e}"


DEFAULT_REPORT_FILENAME = "research_report.md"


def write_report(content: str, filename: str = DEFAULT_REPORT_FILENAME) -> str:
    """Save a Markdown research report to output/<filename>."""
    logger.info("write_report: saving '%s' (%d chars)", filename, len(content))
    try:
        os.makedirs(settings.output_dir, exist_ok=True)
        path = os.path.join(settings.output_dir, filename)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        logger.info("write_report: saved to %s", path)
        return f"Report saved to: {path}"
    except Exception as e:
        logger.error("write_report: error saving '%s': %s", filename, e)
        return f"Error saving report: {e}"


# ---------------------------------------------------------------------------
# JSON Schema definitions для OpenAI tool calling API
# ---------------------------------------------------------------------------

TOOLS_SCHEMA: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": (
                "Search the internet using DuckDuckGo. "
                "Returns titles, URLs, and snippets from multiple sources. "
                "Use this to find relevant pages before reading them in full with read_url."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The search query string. Be specific and use relevant keywords.",
                    }
                },
                "required": ["query"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_url",
            "description": (
                "Fetch and return the full text content of a webpage (up to 5000 chars). "
                "Use this after web_search to read the most relevant articles in detail."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "The full URL of the webpage to fetch (must start with http:// or https://).",
                    }
                },
                "required": ["url"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_report",
            "description": (
                "Save a Markdown research report to the output/ directory. "
                "Use this as the FINAL step after completing all research. "
                "Always use exactly the filename specified in the user's request."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "content": {
                        "type": "string",
                        "description": "The full Markdown content of the report.",
                    },
                    "filename": {
                        "type": "string",
                        "description": (
                            "The filename for the report (must end with .md). "
                            "Use exactly the filename specified by the user."
                        ),
                    },
                },
                "required": ["content", "filename"],
                "additionalProperties": False,
            },
        },
    },
]

# ---------------------------------------------------------------------------
# Dispatch map: name → function
# ---------------------------------------------------------------------------

TOOLS_MAP: dict[str, Any] = {
    "web_search": web_search,
    "read_url": read_url,
    "write_report": write_report,
}
