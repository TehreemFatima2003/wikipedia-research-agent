"""Run one question and collect a trace and simple metrics."""
import re
import time

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage


def ask(graph, question: str, thread_id: str = "default") -> dict:
    cfg = {"configurable": {"thread_id": thread_id}, "recursion_limit": 40}
    start = time.perf_counter()
    state = graph.invoke({"messages": [HumanMessage(question)], "llm_calls": 0}, cfg)
    seconds = time.perf_counter() - start

    messages = state["messages"]
    # only the messages of this turn (after the latest question)
    last_q = max(i for i, m in enumerate(messages) if isinstance(m, HumanMessage))
    turn = messages[last_q + 1:]
    calls = [c for m in turn if isinstance(m, AIMessage) for c in m.tool_calls]
    observations = [m for m in turn if isinstance(m, ToolMessage)]
    answer = str(messages[-1].content)

    # grounding check: every link in the answer must have come from a tool
    def links(text):
        return {u.rstrip(".,;)]*>") for u in re.findall(r"https?://[^\s<>\"]+", text)}

    seen = set()
    for m in messages:
        if isinstance(m, ToolMessage):
            seen |= links(str(m.content))
    cited = links(answer)

    return {
        "question": question,
        "answer": answer,
        "trace": [{"tool": c["name"], "args": c["args"]} for c in calls],
        "observations": [{"tool": m.name, "output": str(m.content)[:600]} for m in observations],
        "llm_calls": state["llm_calls"],
        "tool_calls": len(calls),
        "seconds": round(seconds, 2),
        "tokens": sum((m.usage_metadata or {}).get("total_tokens", 0)
                      for m in turn if isinstance(m, AIMessage)),
        "answer_words": len(answer.split()),
        "links_cited": len(cited),
        "links_grounded": len(cited & seen),
    }
