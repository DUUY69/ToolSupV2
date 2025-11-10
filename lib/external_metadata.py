"""External metadata enrichment using Crossref, Semantic Scholar, Scimago"""

import logging
import re
import time
from functools import lru_cache
from typing import Any, Dict, List, Optional
from urllib.parse import quote_plus

import requests
from requests import HTTPError
from bs4 import BeautifulSoup
from difflib import SequenceMatcher

from caching import get_cache_manager


logger = logging.getLogger(__name__)


def _normalize_title(title: str) -> str:
    if not title:
        return ""
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", "", title.lower())).strip()


def _similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, _normalize_title(a), _normalize_title(b)).ratio()


class CrossrefClient:
    BASE_URL = "https://api.crossref.org/works"

    def __init__(self, contact_email: str = "", cache_ttl: int = 86400):
        self.session = requests.Session()
        user_agent = "ToolSub_V2/1.0"
        if contact_email:
            user_agent += f" (mailto:{contact_email})"
        self.session.headers.update({"User-Agent": user_agent})
        self.cache = get_cache_manager()
        self.cache_ttl = cache_ttl

    def lookup(self, title: str, doi: Optional[str] = None,
               year: Optional[str] = None) -> Dict[str, Any]:
        if doi:
            return self._lookup_by_doi(doi, title)
        return self._search_by_title(title, year)

    def _lookup_by_doi(self, doi: str, fallback_title: str) -> Dict[str, Any]:
        doi = doi.strip()
        if not doi:
            return {}

        cache_key = f"crossref:doi:{doi.lower()}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached

        try:
            resp = self.session.get(f"{self.BASE_URL}/{doi}", timeout=10)
            if resp.status_code == 200:
                item = resp.json().get("message", {})
                metadata = self._parse_item(item, fallback_title)
                if metadata:
                    self.cache.set(cache_key, metadata, self.cache_ttl)
                    return metadata
        except Exception as exc:
            logger.warning(f"Crossref DOI lookup failed: {exc}")
        return {}

    def _search_by_title(self, title: str, year: Optional[str]) -> Dict[str, Any]:
        title = title.strip()
        if not title:
            return {}

        cache_key = f"crossref:title:{title.lower()}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached

        params = {
            "query.title": title,
            "rows": 5,
            "select": "DOI,title,issued,author,container-title,ISSN,URL"
        }
        if year and re.fullmatch(r"(19|20)\d{2}", year):
            params["filter"] = f"from-pub-date:{year}-01-01,until-pub-date:{year}-12-31"

        try:
            resp = self.session.get(self.BASE_URL, params=params, timeout=10)
            resp.raise_for_status()
            items = resp.json().get("message", {}).get("items", [])
            if not items:
                return {}

            best_item = None
            best_score = 0.0
            for item in items:
                item_title = " ".join(item.get("title", []))
                score = _similarity(title, item_title)
                if score > best_score:
                    best_score = score
                    best_item = item

            if best_item and best_score >= 0.6:
                metadata = self._parse_item(best_item, title)
                if metadata:
                    self.cache.set(cache_key, metadata, self.cache_ttl)
                    return metadata
        except Exception as exc:
            logger.warning(f"Crossref title search failed: {exc}")
        return {}

    def _parse_item(self, item: Dict[str, Any], fallback_title: str) -> Dict[str, Any]:
        if not item:
            return {}

        title_list = item.get("title") or []
        title = title_list[0] if title_list else fallback_title

        year = None
        issued = item.get("issued", {})
        if issued:
            date_parts = issued.get("date-parts") or []
            if date_parts and date_parts[0]:
                year = str(date_parts[0][0])

        authors = []
        for author in item.get("author", []):
            given = author.get("given", "").strip()
            family = author.get("family", "").strip()
            if given or family:
                authors.append(" ".join([given, family]).strip())

        return {
            "doi": item.get("DOI", ""),
            "title": title,
            "year": year,
            "authors": authors,
            "journal": " ".join(item.get("container-title", [])) or "",
            "issn": (item.get("ISSN") or [""])[0] if item.get("ISSN") else "",
            "url": item.get("URL", "")
        }


class SemanticScholarClient:
    BASE_URL = "https://api.semanticscholar.org/graph/v1"

    def __init__(self, api_key: str = "", cache_ttl: int = 86400):
        self.session = requests.Session()
        if api_key:
            self.session.headers.update({"x-api-key": api_key})
        self.cache = get_cache_manager()
        self.cache_ttl = cache_ttl

    def lookup(self, title: str, doi: Optional[str] = None) -> Dict[str, Any]:
        if doi:
            data = self._lookup_by_identifier(f"DOI:{doi}")
            if data:
                return data
        if title:
            return self._search_by_title(title)
        return {}

    def _lookup_by_identifier(self, identifier: str) -> Dict[str, Any]:
        cache_key = f"semanticscholar:id:{identifier.lower()}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached

        fields = "title,year,abstract,authors.name,citationCount,influentialCitationCount,references.title,references.year,references.authors.name,url"
        try:
            resp = self.session.get(
                f"{self.BASE_URL}/paper/{identifier}",
                params={"fields": fields},
                timeout=10
            )
            if resp.status_code == 200:
                data = self._parse_paper(resp.json())
                self.cache.set(cache_key, data, self.cache_ttl)
                return data
        except Exception as exc:
            logger.warning(f"Semantic Scholar lookup failed: {exc}")
        return {}

    def _search_by_title(self, title: str) -> Dict[str, Any]:
        title = title.strip()
        if not title:
            return {}

        normalized_title = re.sub(r"[^\w\s]", " ", title)
        normalized_title = re.sub(r"\s+", " ", normalized_title).strip()

        cache_key = f"semanticscholar:title:{normalized_title.lower()}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached

        query_string = normalized_title or title
        fields = "title,year,abstract,authors.name,citationCount,influentialCitationCount,references.title,references.year,references.authors.name,url"
        for attempt in range(3):
            try:
                resp = self.session.get(
                    f"{self.BASE_URL}/paper/search",
                    params={"query": query_string, "limit": 5, "fields": fields},
                    timeout=10
                )
                resp.raise_for_status()
                data = resp.json()
                papers = data.get("data", [])
                if not papers:
                    return {}

                best_paper = None
                best_score = 0.0
                for paper in papers:
                    score = _similarity(title, paper.get("title", ""))
                    if score > best_score:
                        best_score = score
                        best_paper = paper
                if best_paper and best_score >= 0.6:
                    parsed = self._parse_paper(best_paper)
                    self.cache.set(cache_key, parsed, self.cache_ttl)
                    return parsed
                break
            except HTTPError as http_err:
                status = http_err.response.status_code if http_err.response else None
                if status == 429:
                    wait_time = min(5, 2 ** attempt)
                    logger.warning("Semantic Scholar rate limit (429). Chờ %s giây rồi thử lại...", wait_time)
                    time.sleep(wait_time)
                    continue
                logger.warning(f"Semantic Scholar search failed: {http_err}")
                break
            except Exception as exc:
                logger.warning(f"Semantic Scholar search failed: {exc}")
                break
        # Cache kết quả rỗng để tránh retry liên tục
        self.cache.set(cache_key, {}, 3600)
        return {}

    def _parse_paper(self, paper: Dict[str, Any]) -> Dict[str, Any]:
        if not paper:
            return {}
        authors = [a.get("name", "").strip() for a in paper.get("authors", []) if a.get("name")]

        references = []
        for ref in paper.get("references", [])[:10]:
            title = ref.get("title")
            if not title:
                continue
            ref_authors = ", ".join(
                a.get("name", "").strip()
                for a in ref.get("authors", []) if a.get("name")
            )
            references.append({
                "title": title,
                "year": ref.get("year"),
                "authors": ref_authors
            })

        return {
            "title": paper.get("title", ""),
            "year": paper.get("year"),
            "abstract": paper.get("abstract", ""),
            "authors": authors,
            "citationCount": paper.get("citationCount"),
            "influentialCitationCount": paper.get("influentialCitationCount"),
            "references": references,
            "url": paper.get("url", "")
        }


class ScimagoClient:
    SEARCH_URL = "https://www.scimagojr.com/journalsearch.php"
    JOURNAL_URL = "https://www.scimagojr.com/journalrank.php"

    def __init__(self, cache_ttl: int = 604800):  # 7 days
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "ToolSub_V2/1.0 (metadata enrichment)"
        })
        self.cache = get_cache_manager()
        self.cache_ttl = cache_ttl

    def lookup(self, journal_name: str, issn: Optional[str] = None) -> Dict[str, Any]:
        query = (issn or journal_name or "").strip()
        if not query:
            return {}

        cache_key = f"scimago:{query.lower()}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached

        try:
            params = {"q": query, "tip": "iss" if issn else "all", "clean": "0"}
            resp = self.session.get(self.SEARCH_URL, params=params, timeout=10)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")
            link = soup.select_one("a[href*='journalrank.php?journal=']")
            if not link:
                return {}
            href = link.get("href", "")
            match = re.search(r"journal=(\d+)", href)
            if not match:
                return {}
            journal_id = match.group(1)

            journal_resp = self.session.get(
                self.JOURNAL_URL,
                params={"journal": journal_id},
                timeout=10
            )
            journal_resp.raise_for_status()
            data = self._parse_journal_page(journal_resp.text)
            if data:
                self.cache.set(cache_key, data, self.cache_ttl)
                return data
        except Exception as exc:
            logger.warning(f"Scimago lookup failed: {exc}")
        return {}

    def _parse_journal_page(self, html: str) -> Dict[str, Any]:
        soup = BeautifulSoup(html, "html.parser")

        quartile = None
        subject_areas: List[str] = []
        h_index = None

        # Best Quartile and H-index typically in journalmetrics table
        metrics_table = soup.find("table", class_="journalmetrics")
        if metrics_table:
            for row in metrics_table.select("tr"):
                cells = [c.get_text(strip=True) for c in row.select("td")]
                if len(cells) < 2:
                    continue
                label = cells[0].lower()
                value = cells[1]
                if "best quartile" in label:
                    quartile = value
                elif "h index" in label:
                    h_index = value

        subject_section = soup.find("div", id="subjectarea")
        if subject_section:
            for tag in subject_section.select("a"):
                text = tag.get_text(strip=True)
                if text:
                    subject_areas.append(text)

        return {
            "quartile": quartile or "Unknown",
            "h_index": h_index,
            "subject_areas": ", ".join(subject_areas)
        }


class MetadataEnricher:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.crossref = None
        self.semantic = None
        self.scimago = None

        if config.get("enrich_with_crossref", True):
            self.crossref = CrossrefClient(contact_email=config.get("crossref_contact_email", ""))

        if config.get("enrich_with_semantic_scholar", True):
            self.semantic = SemanticScholarClient(api_key=config.get("semantic_scholar_api_key", ""))

        if config.get("enrich_with_scimago", True):
            self.scimago = ScimagoClient()

    def enrich(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        result = metadata.copy()
        title = metadata.get("Name", "")

        crossref_data = {}
        if self.crossref:
            crossref_data = self.crossref.lookup(title=title, doi=metadata.get("DOI"), year=metadata.get("Year"))
            if crossref_data:
                if crossref_data.get("title"):
                    result["Name"] = crossref_data["title"]
                if crossref_data.get("doi"):
                    result["DOI"] = crossref_data["doi"]
                if crossref_data.get("year"):
                    result["Year"] = crossref_data["year"]
                if crossref_data.get("authors"):
                    result["Authors"] = "; ".join(crossref_data["authors"])
                if crossref_data.get("journal"):
                    result["Source Type"] = crossref_data["journal"]
                if crossref_data.get("issn"):
                    result["ISSN"] = crossref_data["issn"]
                result["Crossref URL"] = crossref_data.get("url", "")

        semantic_data = {}
        if self.semantic:
            semantic_data = self.semantic.lookup(title=result.get("Name", title), doi=result.get("DOI"))
            if semantic_data:
                if semantic_data.get("abstract"):
                    result["Abstract"] = semantic_data["abstract"]
                if semantic_data.get("citationCount") is not None:
                    result["Citation Count"] = semantic_data["citationCount"]
                if semantic_data.get("influentialCitationCount") is not None:
                    result["Influential Citation Count"] = semantic_data["influentialCitationCount"]
                if semantic_data.get("authors") and not result.get("Authors"):
                    result["Authors"] = "; ".join(semantic_data["authors"])
                references = semantic_data.get("references", [])
                if references:
                    formatted_refs = []
                    for ref in references[:10]:
                        title = ref.get("title")
                        if not title:
                            continue
                        year = ref.get("year")
                        authors = ref.get("authors") or ""
                        formatted = title
                        if year:
                            formatted += f" ({year})"
                        if authors:
                            formatted += f" - {authors}"
                        formatted_refs.append(formatted)
                    result["Related Papers"] = "; ".join(formatted_refs)
                result["Semantic Scholar URL"] = semantic_data.get("url", "")

        if self.scimago and (result.get("Source Type") or result.get("ISSN")):
            scimago_data = self.scimago.lookup(
                journal_name=result.get("Source Type", ""),
                issn=result.get("ISSN", "")
            )
            if scimago_data:
                result["Journal Quartile"] = scimago_data.get("quartile", "Unknown")
                if scimago_data.get("h_index"):
                    result["Journal H-index"] = scimago_data.get("h_index")
                if scimago_data.get("subject_areas"):
                    result["Journal Subjects"] = scimago_data.get("subject_areas")

        return result


