"""Build report/Technical_Report.docx from team.json and outputs/results.json."""
import json
import os
import re

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

team = json.load(open("team.json", encoding="utf-8"))
data = (json.load(open("outputs/results.json", encoding="utf-8"))
        if os.path.exists("outputs/results.json") else None)

doc = Document()
section = doc.sections[0]
section.page_width, section.page_height = Inches(8.27), Inches(11.69)
section.left_margin = section.right_margin = section.top_margin = section.bottom_margin = Inches(1)
for name, size in (("Normal", 11.5), ("Heading 1", 15), ("Heading 2", 13), ("Title", 20)):
    style = doc.styles[name]
    style.font.name = "Times New Roman"
    fonts = style.element.rPr.rFonts
    for key in ("ascii", "hAnsi", "eastAsia", "cs"):
        fonts.set(qn(f"w:{key}"), "Times New Roman")
    for key in list(fonts.attrib):
        if key.endswith("Theme"):
            del fonts.attrib[key]
    style.font.size = Pt(size)
    if name != "Normal":
        style.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
doc.styles["Normal"].paragraph_format.space_after = Pt(6)
doc.styles["Normal"].paragraph_format.line_spacing = 1.15

H1, H2 = (lambda t: doc.add_heading(t, 1)), (lambda t: doc.add_heading(t, 2))


def para(text, center=False, bold=False):
    p = doc.add_paragraph()
    p.add_run(text).bold = bold
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.JUSTIFY
    return p


def bullets(items):
    for item in items:
        doc.add_paragraph(item, style="List Bullet")


def pending(text):
    doc.add_paragraph().add_run(f"[PENDING: {text}]").font.highlight_color = WD_COLOR_INDEX.YELLOW


def table(rows, widths):
    t = doc.add_table(rows=len(rows), cols=len(rows[0]), style="Light Grid Accent 1")
    for i, row in enumerate(rows):
        for j, value in enumerate(row):
            cell = t.cell(i, j)
            cell.text, cell.width = str(value), Inches(widths[j])
            for run in cell.paragraphs[0].runs:
                run.font.size = Pt(10)


def figure(path, caption, width=6.0, height=None):
    if not os.path.exists(path):
        return pending(f"figure '{caption}' appears after run_experiments.py")
    doc.add_picture(path, width=None if height else Inches(width),
                    height=Inches(height) if height else None)
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.paragraphs[-1].paragraph_format.keep_with_next = True
    para(caption, center=True).runs[0].italic = True


def code(snippet):
    p = doc.add_paragraph()
    run = p.add_run(snippet)
    run.font.name, run.font.size = "Courier New", Pt(8.5)
    p.paragraph_format.line_spacing = 1.0
    shade = OxmlElement("w:shd")
    shade.set(qn("w:val"), "clear")
    shade.set(qn("w:fill"), "F2F2F2")
    p._p.get_or_add_pPr().append(shade)


def excerpt(path, start, end):
    text = open(path, encoding="utf-8").read()
    a = text.index(start)
    return text[a:text.index(end, a)].rstrip()


# ---------------- title page ----------------
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.add_run().add_picture("assets/logo_mcs.jpg", height=Inches(1.1))
p.add_run("        ")
p.add_run().add_picture("assets/logo_nust.png", height=Inches(1.1))
for line in ("Military College of Signals, NUST", "Advanced Software Engineering (SE-860)",
             "Fall 2026  |  Assignment No. 3"):
    para(line, center=True, bold=True)
doc.add_paragraph()
doc.add_paragraph("Design and Implementation of a Multi-Tool AI Agent Using LangGraph",
                  style="Title").alignment = WD_ALIGN_PARAGRAPH.CENTER
para("A Research Assistant Agent with Wikipedia Retrieval, Citation Generation "
     "and Text Summarization", center=True)
doc.add_paragraph()
table([["Group member", "Registration no."]] + [[m["name"], m["reg"]] for m in team["members"]], [3.5, 2.7])
doc.add_paragraph()
para(f"Section / batch: {team['section']}\nSubmitted to: {team['instructor']}\n"
     "Due date: 14 December 2026", center=True)
para(f"GitHub repository: {team['github_url']}", center=True)
doc.add_page_break()

# ---------------- 1 ----------------
H1("1. Introduction and Goal of the Agent")
para("A language model on its own answers from what it absorbed during training. It cannot show where "
     "a claim came from, it may be out of date, and it can produce references that look real but do not "
     "exist. For a student beginning research on a topic these are serious weaknesses. The goal of this "
     "project is an assistant that looks the information up first, condenses it, and attaches a reference "
     "that was built from the source's own metadata.")
para("Given a question in plain English, the agent is expected to:")
bullets(["find the relevant Wikipedia article or articles;",
         "read or summarize them;",
         "produce APA, IEEE or MLA references that point to the exact revision consulted;",
         "handle follow-up questions in the same conversation; and",
         "say that nothing was found instead of inventing an answer."])

H1("2. Methodology")
para("We follow the ReAct pattern [1]: the model alternates between deciding what to do and observing "
     "the result of an action, until it has enough evidence to answer. LangGraph [4] expresses this loop "
     "as a graph whose nodes do the work and whose edges decide what runs next. Tool use follows the "
     "function-calling idea studied in [2], and grounding answers in retrieved text follows the "
     "motivation behind retrieval-augmented generation [3].")
para("Development was done in four steps. First, each tool was written as an ordinary Python function "
     "with a descriptive docstring, which is what the model reads when choosing a tool. Second, the "
     "graph was assembled. Third, the wiring was tested offline with a scripted model and a fake "
     "Wikipedia, so that routing errors could be found without spending API quota. Finally, the agent "
     "was evaluated with six queries that cover single-tool, multi-tool, follow-up and negative cases.")
model = data["meta"]["model"] if data else "openai/gpt-oss-120b"
para(f"The language model is {model} [7], [8], served through the Groq API with temperature 0 to reduce "
     "run-to-run variation.")

# ---------------- 3 ----------------
H1("3. LangGraph Structure and System Architecture")
figure("docs/diagrams/architecture.png", "Figure 1. System architecture and LangGraph workflow")
H2("3.1 Nodes and edges")
table([["Element", "Role"],
       ["llm node", "Calls the model with the system prompt and history; it answers or requests tools."],
       ["4 ToolNodes", "One per tool; each runs the call and returns a ToolMessage."],
       ["START → llm", "Every question enters at the model."],
       ["llm → tool (conditional)", "The router issues one Send per tool call, so independent calls run in parallel."],
       ["tool → llm", "Results go back to the model for the next reasoning step."],
       ["llm → END", "Taken when no tool is requested or the call limit is reached."]], [1.9, 4.4])
H2("3.2 State management")
para("The state is a TypedDict with two fields. messages is annotated with the add_messages reducer, so "
     "each node appends to the history instead of replacing it. llm_calls counts model calls for the "
     "current question and is reset for every new one; after eight calls the graph stops requesting "
     "tools, which prevents an endless loop. A MemorySaver checkpointer stores the state under a thread "
     "identifier. This is why a request such as \"cite that same article\" can be understood. The memory "
     "lives in RAM and is lost when the program exits.")
figure("docs/diagrams/message_flow.png",
       "Figure 2. An illustrative message sequence for one question (actual paths vary)", height=5.0)

# ---------------- 4 ----------------
H1("4. Tools Used")
table([["Tool", "Input", "Output", "How it works"],
       ["wikipedia_search", "query", "5 titles with snippets", "MediaWiki search API [6]"],
       ["wikipedia_article", "title", "URL and opening text", "Plain-text extract, cut to 3000 characters"],
       ["summarize_text", "title or text", "Key sentences, word counts", "Extractive scoring after Luhn [5]"],
       ["generate_citation", "title, style", "APA / IEEE / MLA entry", "Revision id and date from the API"]],
      [1.6, 1.0, 1.6, 2.1])
para("The summarizer is deliberately not another model call. It splits the article into sentences, "
     "scores each by the frequency of its content words (divided by the square root of the sentence "
     "length, with a small bonus for early sentences), and returns the best ones in their original order. "
     "It is repeatable, costs no tokens and lets a long article be processed without sending all of it "
     "to the model. The citation tool fills a fixed template from retrieved metadata, so the model never "
     "has to recall a title, date or link.")

# ---------------- 5 ----------------
H1("5. Code Explanation")
table([["File", "Purpose"], ["agent/state.py", "Graph state definition"],
       ["agent/tools.py", "The four tools and their helper functions"],
       ["agent/graph.py", "System prompt, LLM node, router and graph assembly"],
       ["agent/runner.py", "Runs a question and records the trace and metrics"],
       ["run_experiments.py", "Test queries, saved outputs and charts"],
       ["tests/test_offline.py", "Offline tests of routing, loop guard and tools"]], [2.0, 4.3])
H2("5.1 State")
code(excerpt("agent/state.py", "class AgentState", "llm_calls: int") + "\n    llm_calls: int")
H2("5.2 Binding tools and routing")
para("bind_tools() sends each tool's name, parameters and description to the model. The model replies "
     "either with text or with structured tool calls, and the router turns each call into a Send to the "
     "matching ToolNode.")
code(excerpt("agent/graph.py", "    def llm_node", "    graph = StateGraph"))
H2("5.3 Graph assembly")
code(excerpt("agent/graph.py", "    graph = StateGraph", "    return graph.compile")
     + "\n    return graph.compile(checkpointer=checkpointer or MemorySaver())")
H2("5.4 Error handling")
para("Tools return errors as readable text instead of raising exceptions, so the model can react, for "
     "example by searching again after a wrong title. The system prompt also tells the model to treat "
     "tool output as information and not as instructions, which lowers (but does not remove) the risk "
     "from hostile text in a retrieved page.")

# ---------------- 6 ----------------
H1("6. Results")
para("Offline tests with a scripted model check sequential and parallel routing, the eight-call loop "
     "guard, the summarizer, the three citation formats and the missing-article case. These test the "
     "program logic only; the runs below use the live model and Wikipedia.")
if not data:
    pending("add GROQ_API_KEY, run 'python run_experiments.py', then run 'python build_report.py' again")
else:
    res = data["results"]
    para(f"Run date: {data['meta']['run_at']}. Model: {data['meta']['model']}.")
    H2("6.1 Metrics")
    table([["Query", "LLM calls", "Tool calls", "Time (s)", "Tokens", "Expected tools used", "Links grounded"]]
          + [[r["id"], r["llm_calls"], r["tool_calls"], r["seconds"], r["tokens"], f"{r['coverage']:.0%}",
              f"{r['links_grounded']}/{r['links_cited']}"] for r in res],
          [0.6, 0.7, 0.7, 0.8, 0.8, 1.2, 1.1])
    para("\"Expected tools used\" is the share of the tools we expected for a query that were actually "
         "called. \"Links grounded\" counts the links in the answer that also appear in a tool result; "
         "a link that does not would indicate an invented or altered reference.")
    cited = sum(r["links_cited"] for r in res)
    good = sum(r["links_grounded"] for r in res)
    slow = max(res, key=lambda r: r["seconds"])
    para(f"Across {len(res)} queries the agent made {sum(r['tool_calls'] for r in res)} tool calls. "
         f"Mean coverage of expected tools was {sum(r['coverage'] for r in res) / len(res):.0%}, and "
         f"{good} of {cited} cited links were grounded. The slowest query was {slow['id']} "
         f"({slow['seconds']} s); times include network delay and any rate-limit retries.")
    H2("6.2 Sample interactions")
    for r in res:
        doc.add_heading(f"{r['id']}: {r['question']}", 3)
        para("Tool path: " + (" → ".join(s["tool"] for s in r["trace"]) or "none"))
        answer = re.sub(r"\*\*|^#+\s*", "", r["answer"], flags=re.M)
        doc.add_paragraph(answer).paragraph_format.left_indent = Inches(0.3)
    H2("6.3 Visualizations")
for name, caption in (("tool_usage", "Figure 3. Tool invocations"), ("steps", "Figure 4. Tool calls per query"),
                      ("latency", "Figure 5. Response time per query"), ("tokens", "Figure 6. Tokens per query")):
    if data:
        figure(f"outputs/{name}.png", caption, 5.2)
H2("6.4 Our assessment of output quality")
notes = "outputs/observations.txt"
if os.path.exists(notes):
    for line in open(notes, encoding="utf-8").read().splitlines():
        if line.strip():
            para(line)
else:
    pending("read each answer against its article, then write your judgement of accuracy, completeness "
            "and citation format in outputs/observations.txt and rebuild")

# ---------------- 7 ----------------
H1("7. Discussion")
H2("7.1 Strengths")
bullets(["References are built from retrieved metadata and link to a fixed revision, so a reader can check them.",
         "The graph is small and each tool has its own node, which makes the execution path easy to trace.",
         "Extractive summarization is repeatable and adds no model cost.",
         "Thread-based memory supports follow-up questions, and the loop guard limits wasted calls."])
H2("7.2 Limitations")
bullets(["Wikipedia is a tertiary source that anyone can edit; serious academic work should follow its references to primary sources.",
         "The summarizer selects sentences but does not rewrite them, so the result can read as disconnected, and its sentence splitting is simple and English only.",
         "Only the first 3000 characters are returned by the article tool, so details further down can be missed.",
         "The link check shows that a link came from a tool, not that every sentence is supported by the article.",
         "Free-tier rate limits slow multi-step questions, and results depend on a hosted model that may be withdrawn.",
         "Six queries are enough for a demonstration but not for a statistical evaluation."])
H2("7.3 Potential improvements")
bullets(["Retrieve relevant passages by embedding similarity instead of taking the opening text.",
         "Add scholarly sources such as arXiv or Crossref and export BibTeX.",
         "Add a verification node that checks each claim against the retrieved text before answering.",
         "Persist memory in a database and provide a web interface.",
         "Evaluate on a larger labelled question set and compare several models."])

H1("References")
for ref in [
    "[1] S. Yao, J. Zhao, D. Yu, N. Du, I. Shafran, K. Narasimhan, and Y. Cao, \"ReAct: Synergizing reasoning and acting in language models,\" in Proc. ICLR, 2023. https://arxiv.org/abs/2210.03629",
    "[2] T. Schick et al., \"Toolformer: Language models can teach themselves to use tools,\" in Proc. NeurIPS, 2023. https://arxiv.org/abs/2302.04761",
    "[3] P. Lewis et al., \"Retrieval-augmented generation for knowledge-intensive NLP tasks,\" in Proc. NeurIPS, 2020. https://arxiv.org/abs/2005.11401",
    "[4] LangChain, \"LangGraph overview,\" documentation. https://docs.langchain.com/oss/python/langgraph/overview",
    "[5] H. P. Luhn, \"The automatic creation of literature abstracts,\" IBM J. Res. Dev., vol. 2, no. 2, pp. 159-165, 1958.",
    "[6] MediaWiki, \"API: Main page.\" https://www.mediawiki.org/wiki/API:Main_page",
    "[7] OpenAI, \"gpt-oss-120b & gpt-oss-20b model card,\" 2025. https://arxiv.org/abs/2508.10925",
    "[8] Groq, \"Supported models,\" documentation. https://console.groq.com/docs/models",
]:
    doc.add_paragraph(ref)

# page numbers
p = section.footer.paragraphs[0]
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
field = OxmlElement("w:fldSimple")
field.set(qn("w:instr"), "PAGE")
p._p.append(field)
section.different_first_page_header_footer = True

os.makedirs("report", exist_ok=True)
doc.save("report/Technical_Report.docx")
print("Saved report/Technical_Report.docx  (open in Word and use Save As > PDF)")
