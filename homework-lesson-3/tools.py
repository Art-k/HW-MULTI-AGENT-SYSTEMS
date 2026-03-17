import logging
import os

import trafilatura
from ddgs import DDGS
from langchain.tools import tool

from config import Settings

settings = Settings()
logger = logging.getLogger(__name__)


@tool
def web_search(query: str) -> str:
    """Search the internet for information using DuckDuckGo.
    Returns titles, URLs, and snippets from multiple sources.
    Use this to find relevant pages before reading them in full with read_url.
    """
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

        logger.debug("web_search: result:\n%s", "\n".join(lines))
        return "\n".join(lines)
    except Exception as e:
        logger.error("web_search: error for query='%s': %s", query, e)
        return f"Search error: {e}"


@tool
def read_url(url: str) -> str:
    """Fetch and return the full text content of a webpage.
    Useful for reading articles in detail after finding them via web_search.
    Returns up to 5000 characters of the main article text.
    """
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


@tool
def write_report(filename: str, content: str) -> str:
    """Save a Markdown research report to the output/ directory.
    Use this as the final step after completing your research.
    Returns the full path to the saved file.
    """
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
