from fanus.adapters.arxiv_adapter import ArxivAdapter
from fanus.adapters.crossref_adapter import CrossrefAdapter
from fanus.adapters.pubmed_adapter import PubMedAdapter
from fanus.adapters.wikipedia_adapter import WikipediaAdapter
from fanus.adapters.github_adapter import GitHubAdapter
from fanus.adapters.hackernews_adapter import HackerNewsAdapter


from concurrent.futures import ThreadPoolExecutor, wait


class KnowledgeGateway:

    def __init__(self):
        self.arxiv = ArxivAdapter()
        self.crossref = CrossrefAdapter()
        self.pubmed = PubMedAdapter()
        self.wikipedia = WikipediaAdapter()
        self.github = GitHubAdapter()
        self.hn = HackerNewsAdapter()

    DEADLINE_SECONDS = 8

    def search_all(self, query, limit=3, deadline=None):
        # F-39: the six adapters run concurrently, so the total is about the slowest one, not the sum.
        # F-73: and the total is capped. The old `with ThreadPoolExecutor` block waited for EVERY thread on exit, so a source
        # that hung held the whole request however short the per-result timeout was. Now the call returns at the deadline with
        # the default for any source that has not answered; a straggler thread finishes (or times out) in the background.
        deadline = self.DEADLINE_SECONDS if deadline is None else deadline
        jobs = {
            "arxiv": (lambda: self.arxiv.search(query, limit), []),
            "crossref": (lambda: self.crossref.search(query, limit), []),
            "pubmed": (lambda: self.pubmed.search(query, limit), []),
            "wikipedia": (lambda: self.wikipedia.search(query), None),
            "github": (lambda: self.github.search_repos(query, limit), []),
            "hn": (lambda: self.hn.search(query, limit), []),
        }
        results = {name: default for name, (_fn, default) in jobs.items()}
        executor = ThreadPoolExecutor(max_workers=6)
        futures = {name: executor.submit(fn) for name, (fn, _default) in jobs.items()}
        done, _pending = wait(futures.values(), timeout=deadline)
        for name, future in futures.items():
            if future in done:
                try:
                    results[name] = future.result()
                except Exception:
                    pass                      # keep the default
        executor.shutdown(wait=False, cancel_futures=True)
        return results

    @staticmethod
    def compact_items(results, per_source=2, max_items=8):
        """F-62: the content of the results used to be thrown away; this keeps a title, a short snippet and a url per item."""
        items = []
        for source, found in results.items():
            entries = found if isinstance(found, list) else ([found] if found else [])
            for entry in entries[:per_source]:
                if not isinstance(entry, dict):
                    entry = {"title": str(entry)}
                title = " ".join(str(entry.get("title") or entry.get("name") or "").split())[:160]
                snippet = " ".join(str(entry.get("summary") or entry.get("description") or "").split())[:200]
                if title or snippet:
                    items.append({"source": source, "title": title, "snippet": snippet, "url": str(entry.get("url") or "")[:200]})
        return items[:max_items]

    def quick_search(self, query):
        results = self.search_all(query, limit=2)
        total = sum(len(v) if isinstance(v, list) else (1 if v else 0) for v in results.values())
        return {"query": query, "total_results": total, "sources": list(results.keys()), "items": self.compact_items(results)}