"""Run the test queries, save outputs and draw the result charts."""
import json
import os
import sys
import time
from collections import Counter
from datetime import datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from agent import config
from agent.graph import build_graph
from agent.runner import ask

# (id, conversation thread, question, tools we expect to be used)
QUERIES = [
    ("Q1", "t1", "What is retrieval-augmented generation? Give a short summary with an APA citation.",
     {"generate_citation"}),
    ("Q2", "t2", "Compare supervised learning and reinforcement learning. Cite both articles in IEEE style.",
     {"wikipedia_article", "generate_citation"}),
    ("Q3", "t3", "Summarize the Wikipedia article on Alan Turing in 5 bullet points with an MLA citation.",
     {"summarize_text", "generate_citation"}),
    ("Q4", "t4", "Search for articles about software architecture patterns, pick the most relevant one, "
                 "explain it and cite it.", {"wikipedia_search", "generate_citation"}),
    ("Q5", "t4", "Now give me the IEEE citation for that same article.",  # follow-up: tests memory
     {"generate_citation"}),
    ("Q6", "t6", "What does Wikipedia say about the Zorblax-9000 quantum toaster protocol?",
     {"wikipedia_search"}),  # negative test: the agent should not invent anything
]
PAUSE_SECONDS = int(os.getenv("PAUSE_SECONDS", "45"))  # free-tier rate limit


def chart(filename, title, labels, values, ylabel):
    plt.figure(figsize=(7, 3.6))
    bars = plt.bar(labels, values, color="#2f5d8a")
    plt.bar_label(bars)
    plt.title(title)
    plt.ylabel(ylabel)
    plt.margins(y=0.15)
    plt.tight_layout()
    plt.savefig(f"outputs/{filename}", dpi=160)
    plt.close()


def main():
    if not os.getenv("GROQ_API_KEY"):
        sys.exit("GROQ_API_KEY is missing. Copy .env.example to .env and add your free key.")
    os.makedirs("outputs", exist_ok=True)
    graph = build_graph()
    results = []
    for number, (qid, thread, question, expected) in enumerate(QUERIES):
        if number:
            time.sleep(PAUSE_SECONDS)
        print(f"{qid}: {question}")
        result = ask(graph, question, thread)
        used = {step["tool"] for step in result["trace"]}
        result.update(id=qid, expected=sorted(expected), used=sorted(used),
                      coverage=round(len(used & expected) / len(expected), 2))
        results.append(result)
        print(f"    tools={[s['tool'] for s in result['trace']]}  {result['seconds']} s")

    meta = {"model": config.MODEL_NAME, "run_at": datetime.now().strftime("%d %B %Y, %H:%M")}
    with open("outputs/results.json", "w", encoding="utf-8") as file:
        json.dump({"meta": meta, "results": results}, file, indent=2, ensure_ascii=False)

    with open("outputs/sample_outputs.md", "w", encoding="utf-8") as file:
        file.write(f"# Sample outputs\n\nModel: `{meta['model']}`. Run: {meta['run_at']}.\n")
        for r in results:
            steps = " -> ".join(s["tool"] for s in r["trace"]) or "no tools"
            file.write(f"\n## {r['id']}. {r['question']}\n\n**Tool path:** {steps}\n\n{r['answer']}\n")

    ids = [r["id"] for r in results]
    usage = Counter(s["tool"] for r in results for s in r["trace"])
    names = ["wikipedia_search", "wikipedia_article", "summarize_text", "generate_citation"]
    chart("tool_usage.png", "Tool invocations over all queries",
          [n.replace("_", "\n") for n in names], [usage[n] for n in names], "calls")
    chart("latency.png", "Response time per query", ids, [r["seconds"] for r in results], "seconds")
    chart("tokens.png", "LLM tokens per query", ids, [r["tokens"] for r in results], "tokens")
    chart("steps.png", "Tool calls per query (multi-step behaviour)",
          ids, [r["tool_calls"] for r in results], "tool calls")
    print("\nSaved to outputs/. Next: python build_report.py")


if __name__ == "__main__":
    main()
