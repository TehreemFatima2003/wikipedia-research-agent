"""Regenerate the diagrams (needs Graphviz's `dot`; the PNGs are already in the repo)."""
import subprocess

STYLE = 'graph [dpi=170, fontname=Helvetica]; node [shape=box, style="rounded,filled", fillcolor="#e8f0f8", fontname=Helvetica, fontsize=11]; edge [fontname=Helvetica, fontsize=9, color="#444444"];'

DIAGRAMS = {
    "architecture": """rankdir=TB;
      user [label="User\\n(CLI / notebook)", fillcolor="#fdf1dc"];
      subgraph cluster_g { label="LangGraph StateGraph  (state: messages, llm_calls)";
        start [label="START", shape=circle]; llm [label="LLM node\\ngpt-oss-120b + bind_tools()", fillcolor="#d9ead3"];
        s [label="ToolNode\\nwikipedia_search"]; a [label="ToolNode\\nwikipedia_article"];
        m [label="ToolNode\\nsummarize_text"]; c [label="ToolNode\\ngenerate_citation"]; end [label="END", shape=circle]; }
      mem [label="MemorySaver\\ncheckpointer", shape=cylinder];
      api [label="Wikipedia (MediaWiki Action API)", fillcolor="#eeeeee"];
      user -> start [label="question"]; start -> llm;
      llm -> s [style=dashed]; llm -> a [style=dashed]; llm -> m [style=dashed]; llm -> c [style=dashed, label="Send per tool call"];
      s -> llm; a -> llm; m -> llm; c -> llm [label="ToolMessage"];
      llm -> end [label="no tool calls"]; end -> user [label="answer + references"];
      llm -> mem [dir=both, style=dotted];
      s -> api; a -> api; m -> api; c -> api;""",
    "message_flow": """rankdir=TB; nodesep=0.3; ranksep=0.25;
      h [label="1. HumanMessage: question"];
      a1 [label="2. AIMessage: tool_call wikipedia_search", fillcolor="#d9ead3"];
      t1 [label="3. ToolMessage: matching titles"];
      a2 [label="4. AIMessage: tool_call summarize_text", fillcolor="#d9ead3"];
      t2 [label="5. ToolMessage: key sentences + URL"];
      a3 [label="6. AIMessage: tool_call generate_citation", fillcolor="#d9ead3"];
      t3 [label="7. ToolMessage: formatted reference"];
      a4 [label="8. AIMessage: final answer (no tool calls)", fillcolor="#fdf1dc"];
      h -> a1 -> t1 -> a2 -> t2 -> a3 -> t3 -> a4;""",
}

for name, body in DIAGRAMS.items():
    subprocess.run(["dot", "-Tpng", "-o", f"docs/diagrams/{name}.png"],
                   input=f"digraph G {{ {STYLE} {body} }}", text=True, check=True)
    print("wrote", name)
