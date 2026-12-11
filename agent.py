import sys
from typing import TypedDict, List, Dict, Any
import requests
from bs4 import BeautifulSoup
from langchain_ollama import ChatOllama
from langgraph.graph import StateGraph, END

SEARXNG_SEARCH_URL = "https://my-searxng-pprl.onrender.com/search"
SEARXNG_FETCH_URL = "https://my-searxng-pprl.onrender.com/fetch"


class ResearchState(TypedDict):
    question: str
    model: str
    rephrased_query: str
    filtered_results: List[Dict[str, Any]]
    pulled_pages: List[str]
    answer: str


def rephrase_node(state: ResearchState) -> dict:
    llm = ChatOllama(model=state["model"], temperature=0.2)
    prompt = (
        "Rephrase the following user question into a concise, effective web search query. "
        "Return ONLY the search query, nothing else.\n\n"
        f"Question: {state['question']}"
    )
    resp = llm.invoke(prompt)
    query = str(resp.content).strip().strip('"').strip("'")
    return {"rephrased_query": query}


def search_and_filter_node(state: ResearchState) -> dict:
    params = {
        "q": state["rephrased_query"],
        "format": "json",
        "categories": "general",
    }
    resp = requests.get(SEARXNG_SEARCH_URL, params=params, timeout=20)
    resp.raise_for_status()
    results = resp.json().get("results", [])

    keywords = [w for w in state["rephrased_query"].lower().split() if len(w) > 2]
    seen = set()
    filtered = []
    for r in results:
        url = r.get("url")
        if not url or url in seen:
            continue
        seen.add(url)
        hay = f"{r.get('title', '')} {r.get('content', '')}".lower()
        if not keywords or any(k in hay for k in keywords):
            filtered.append(r)
        if len(filtered) >= 25:
            break

    return {"filtered_results": filtered}


def pull_pages_node(state: ResearchState) -> dict:
    pulled = []
    for idx, r in enumerate(state["filtered_results"], start=1):
        url = r.get("url", "")
        title = r.get("title", url)
        snippet = r.get("content", "")
        text = snippet
        try:
            res = requests.get(SEARXNG_FETCH_URL, params={"url": url}, timeout=15)
            if res.ok:
                soup = BeautifulSoup(res.text, "html.parser")
                for tag in soup(["script", "style", "nav", "footer", "header", "noscript"]):
                    tag.decompose()
                cleaned = " ".join(soup.get_text(" ").split())
                if cleaned:
                    text = cleaned[:8000]
        except Exception:
            pass
        pulled.append(f"[{idx}] {title}\nURL: {url}\nContent:\n{text}")
    return {"pulled_pages": pulled}


def synthesize_node(state: ResearchState) -> dict:
    llm = ChatOllama(model=state["model"], num_ctx=8192, num_predict=2048)
    pages = state["pulled_pages"]
    batch_size = 3
    sections = []

    for i in range(0, len(pages), batch_size):
        batch = pages[i : i + batch_size]
        batch_context = "\n\n---\n\n".join(p[:1800] for p in batch)
        prompt = (
            "Extract all relevant facts, details, and key points answering the question below "
            "from these web pages. Use bullet points and inline citations [n].\n\n"
            f"Question: {state['question']}\n\nPages:\n{batch_context}"
        )
        resp = llm.invoke(prompt)
        header = f"### Batch {i // batch_size + 1} (Sources {i + 1}–{i + len(batch)})"
        sections.append(f"{header}\n{resp.content}")

    return {"answer": "\n\n".join(sections)}


def build_agent():
    graph = StateGraph(ResearchState)
    graph.add_node("rephrase", rephrase_node)
    graph.add_node("search_and_filter", search_and_filter_node)
    graph.add_node("pull_pages", pull_pages_node)
    graph.add_node("synthesize", synthesize_node)

    graph.set_entry_point("rephrase")
    graph.add_edge("rephrase", "search_and_filter")
    graph.add_edge("search_and_filter", "pull_pages")
    graph.add_edge("pull_pages", "synthesize")
    graph.add_edge("synthesize", END)
    return graph.compile()


def run_research(question: str, model: str = "qwen3:0.6b") -> ResearchState:
    app = build_agent()
    return app.invoke({
        "question": question,
        "model": model,
        "rephrased_query": "",
        "filtered_results": [],
        "pulled_pages": [],
        "answer": "",
    })


if __name__ == "__main__":
    q = " ".join(sys.argv[1:]).strip() or "tell the story of elon musk"
    result = run_research(q)
    print(f"\nRephrased Query: {result['rephrased_query']}")
    print(f"Pulled Pages: {len(result['pulled_pages'])}\n")
    print(result["answer"])
