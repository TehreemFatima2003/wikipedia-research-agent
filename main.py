"""Interactive chat:  python main.py      Single question:  python main.py "What is DevOps?" """
import os
import sys

from agent import config  # loads .env
from agent.graph import build_graph
from agent.runner import ask


def show(result):
    for step in result["trace"]:
        print(f"  [tool] {step['tool']}({step['args']})")
    print(f"\n{result['answer']}\n")
    print(f"({result['llm_calls']} LLM calls, {result['tool_calls']} tool calls, {result['seconds']} s)\n")


def main():
    if not os.getenv("GROQ_API_KEY"):
        sys.exit("GROQ_API_KEY is missing. Copy .env.example to .env and add your free key.")
    graph = build_graph()
    if len(sys.argv) > 1:
        show(ask(graph, " ".join(sys.argv[1:])))
        return
    print("Research assistant. Type 'exit' to quit.")
    while (question := input("> ").strip()).lower() not in {"exit", "quit"}:
        if question:
            show(ask(graph, question))


if __name__ == "__main__":
    main()
