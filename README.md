# Self-RAG Evidence Assistant

I built this project while studying [Self-RAG](https://arxiv.org/abs/2310.11511) to understand how a question-answering system can retrieve evidence, check its own answer, and revise it when the available evidence is insufficient.

The application accepts PDF, TXT and DOCX documents. After asking a question, you can inspect the retrieved passages, their similarity scores, the generated answer and its critique.

This is a small educational implementation inspired by the paper, not a reproduction of the original trained Self-RAG model.

## Demo

![Application screenshot](assets/demo.png)

## How it works

The documents are split into text chunks and embedded using Sentence Transformers. Relevant chunks are retrieved for the question, then evaluated before being passed to the language model. The generated answer is checked against the evidence, revised when needed and evaluated again.

The interface displays the answer alongside the retrieved passages and a reflection summary. Results can also be downloaded as a text file.

I used Python, Streamlit, FastAPI, Sentence Transformers and the Groq API for this project.

## Running locally

Clone the repository and create a virtual environment:

```bash
git clone https://github.com/fatsed/self-rag-evidence-assistant.git
cd self-rag-evidence-assistant
python -m venv .venv
```

Activate it on Windows with `.venv\Scripts\activate`, or on Linux/macOS with `source .venv/bin/activate`.

```bash
python -m pip install -r requirements.txt
```

Create a `.env` file in the project directory using [.env.example](.env.example) as a reference:

```env
GROQ_API_KEY=your_groq_api_key_here
```

Keep your actual API key out of Git. Relevant document text and questions may be sent to the external Groq API, so avoid uploading confidential material.

Start the interface:

```bash
streamlit run app.py
```

Alternatively, run the FastAPI backend:

```bash
uvicorn api:app --reload
```

Open [localhost:8000/docs](http://localhost:8000/docs) for the interactive API documentation. The `POST /ask-file` endpoint accepts a file, a question, and optional `top_k` and `min_score` parameters as multipart form data. `GET /health` is available for a basic health check.

## Project files

```text
app.py              Streamlit interface
api.py              FastAPI backend
download_model.py   Embedding model helper
src/                Retrieval, generation, critique and revision
examples/           Example outputs
notes/              Notes from studying the paper
assets/             Demo screenshot
```

The main workflow is in [src/pipeline.py](src/pipeline.py). A sample result is available in [examples/example_outputs.md](examples/example_outputs.md).

## Notes and limitations

The project uses a language model through an API rather than training a model with Self-RAG reflection tokens. Evidence relevance and answer support are estimated by the application; they are not guarantees that an answer is correct.

A formal evaluation dataset and automated evaluation are not included yet. Retrieval quality depends on the documents and settings, and model critiques can be inconsistent. This is a learning project, not a system intended for high-stakes decisions.

My study notes are in [notes/](notes/), including a [paper summary](notes/paper_summary.md) and a [comparison with traditional RAG](notes/traditional_rag.md).

## Reference

[Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection](https://arxiv.org/abs/2310.11511) · [Original implementation](https://github.com/akariasai/self-rag)

Licensed under the [MIT License](LICENSE).
