"""Offline tests: a scripted model and a fake Wikipedia check the wiring without any API.

Run:  python -m pytest -q
"""
from datetime import date, datetime

from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage

from agent import tools
from agent.graph import build_graph
from agent.runner import ask

TEXT = ("Software testing checks whether software behaves as expected. "
        "Testing can reveal software defects before the software is released. "
        "The weather in some places is often very pleasant in spring. "
        "Software testing cannot prove that software has no defects at all.")
PAGE = {"title": "Software testing", "extract": TEXT,
        "fullurl": "https://en.wikipedia.org/wiki/Software_testing",
        "revisions": [{"revid": 123, "timestamp": "2026-01-05T10:00:00Z"}]}


class ScriptedModel(FakeMessagesListChatModel):
    def bind_tools(self, tools, **kwargs):
        return self


def call(name, args, i):
    return {"name": name, "args": args, "id": f"call_{i}", "type": "tool_call"}


def test_multi_step_and_parallel_tool_calls(monkeypatch):
    monkeypatch.setattr(tools, "_page", lambda title: PAGE)
    model = ScriptedModel(responses=[
        AIMessage(content="", tool_calls=[call("summarize_text", {"title": "Software testing", "sentences": 2}, 1),
                                          call("generate_citation", {"title": "Software testing"}, 2)]),
        AIMessage(content="", tool_calls=[call("wikipedia_article", {"title": "Software testing"}, 3)]),
        AIMessage(content="Done. https://en.wikipedia.org/wiki/Software_testing"),
    ])
    result = ask(build_graph(model), "Explain software testing")
    assert [s["tool"] for s in result["trace"]] == ["summarize_text", "generate_citation", "wikipedia_article"]
    assert result["llm_calls"] == 3
    assert len(result["observations"]) == 3
    assert result["links_cited"] == result["links_grounded"] == 1


def test_loop_guard_stops_endless_tool_calls(monkeypatch):
    monkeypatch.setattr(tools, "_page", lambda title: PAGE)
    model = ScriptedModel(responses=[
        AIMessage(content="", tool_calls=[call("wikipedia_article", {"title": "x"}, i)]) for i in range(20)])
    assert ask(build_graph(model), "loop")["llm_calls"] == 8


def test_summarizer_keeps_relevant_sentences():
    summary = tools.extractive_summary(TEXT, 2)
    assert "weather" not in summary and len(summary) < len(TEXT)


def test_citation_styles():
    args = ("Software testing", "https://x.org", datetime(2026, 1, 5), date(2026, 12, 13))
    assert "(2026, January 5)" in tools.format_citation(*args, "apa")
    assert "Accessed: Dec. 13, 2026" in tools.format_citation(*args, "ieee")
    assert "Accessed 13 December 2026" in tools.format_citation(*args, "mla")


def test_missing_article(monkeypatch):
    monkeypatch.setattr(tools, "_page", lambda title: None)
    assert "cannot be cited" in tools.generate_citation.invoke({"title": "Nope"})
