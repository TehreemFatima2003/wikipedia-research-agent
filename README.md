# Wikipedia Research Assistant (LangGraph)

An AI agent that searches Wikipedia, summarizes articles and generates APA / IEEE / MLA citations.
Coursework for SE-860 Advanced Software Engineering, MCS, NUST.

![Architecture](docs/diagrams/architecture.png)

## Setup (Python 3.10+)

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # Windows: copy .env.example .env
```

Put a free Groq API key (https://console.groq.com/keys) in `.env`.

## Run

```bash
python -m pytest -q                # offline tests, no key needed
python main.py                     # interactive chat
python run_experiments.py          # 6 test queries, outputs and charts (a few minutes)
python build_report.py             # report/Technical_Report.docx
jupyter notebook demo.ipynb        # notebook demo
```

## Tools

| Tool | Purpose |
|---|---|
| `wikipedia_search` | Find article titles |
| `wikipedia_article` | Read the opening of an article |
| `summarize_text` | Frequency-based extractive summary |
| `generate_citation` | APA / IEEE / MLA reference to the exact revision |

## Layout

`agent/` code, `docs/diagrams/` figures, `outputs/` sample outputs and charts (created by
`run_experiments.py`), `tests/` offline tests.

## Notes
* Never commit `.env`.
* If the model is retired, set `MODEL_NAME` in `.env` to another tool-capable Groq model.
