# slm-sql-bench

A lightweight benchmarking harness for evaluating **Small Language Models (SLMs)** on **natural language → SQL generation** tasks.

The project provides a reproducible framework for testing how well different models translate natural language questions into SQL queries and execute them against a database.

The benchmark focuses on:

* SQL generation accuracy
* query execution success
* latency and performance
* result preview and validation

The initial benchmark uses the **Chinook SQLite dataset**, a commonly used sample database representing a digital media store.

---

## Features

* Simple CLI interface
* Pluggable model backends (Stub, Ollama, others possible)
* JSONL benchmark output
* SQLite execution for deterministic results
* Clean architecture suitable for extension
* Docker support for reproducible environments

---

## Architecture

The project separates responsibilities into small focused modules:

```
src/slm_sql_bench/

cli.py          Command-line interface
runner.py       Benchmark execution engine
db.py           SQLite utilities
prompts.py      Prompt construction
models/         Model backends
summarize.py    Benchmark result analysis
config.py       Configuration objects
```

Each benchmark case contains:

* a natural language question
* a generated SQL query
* execution results
* metadata such as latency and errors

---

## Installation

### Local development

Clone the repository and create a virtual environment.

```
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

Run tests:

```
pytest
```

Lint the project:

```
pylint src/slm_sql_bench tests
```

## Using Ollama Models

The benchmark can run against local models using **Ollama**.

Ollama provides an easy way to run open-source LLMs locally.

### 1. Install Ollama

Linux / WSL:

```
curl -fsSL https://ollama.com/install.sh | sh
```

Mac:

```
brew install ollama
```

Windows:

Download and install from:

https://ollama.com/download

---

### 2. Start the Ollama server

```
ollama serve
```

The server will start on:

```
http://localhost:11434
```

---

### 3. Download a model

Example small model suitable for local testing:

```
ollama pull qwen2.5:3b-instruct
```

Other useful models:

```
ollama pull llama3:8b
ollama pull mistral
```

---

### 4. Run the benchmark with Ollama

```
slm-sql-bench run \
  --backend-name ollama \
  --model qwen2.5:3b-instruct \
  --out results.jsonl
```

Example output:

```
[1/10] genre: OK (1.2s)
[2/10] number_employees: OK (0.9s)
...
Total run time: 14.7s
```

---

### Running inside Docker

If the benchmark runs inside Docker but Ollama runs on the host:

```
docker run --rm \
  --network host \
  slm-sql-bench run \
  --backend-name ollama \
  --model qwen2.5:3b-instruct
```

This allows the container to connect to the host Ollama server.

---

## Running the Benchmark

Example using the stub backend:

```
slm-sql-bench run
```

Example using an Ollama model:

```
slm-sql-bench run \
  --backend-name ollama \
  --model qwen2.5:3b-instruct \
  --out results.jsonl
```

Example output:

```
[1/10] genre: OK (0.2s)
[2/10] number_employees: OK (0.1s)
...
Total run time: 4.3s
```

---

## Summarizing Results

After a run, summarize the results:

```
slm-sql-bench summarize results.jsonl
```

This produces a human-readable report summarizing success rate and performance.

---

## Running with Docker

Build the container:

```
docker build -t slm-sql-bench .
```

Run the benchmark:

```
docker run --rm slm-sql-bench run
```

Running with an Ollama backend:

```
docker run --rm \
  --network host \
  slm-sql-bench run \
  --backend-name ollama \
  --model qwen2.5:3b-instruct
```

---

## Example Benchmark Case

Example natural language task:

```
Top 3 total invoice amount by billing country
```

A model must generate SQL similar to:

```
SELECT BillingCountry, SUM(Total)
FROM Invoice
GROUP BY BillingCountry
ORDER BY SUM(Total) DESC
LIMIT 3;
```

The harness records:

* generated SQL
* execution success
* query latency
* preview rows

---

## Extending the Benchmark

New model backends can be added under:

```
src/slm_sql_bench/models/
```

Implement the `ModelBackend` interface and plug it into the CLI.

Additional benchmark cases can be added in:

```
runner.py → default_cases()
```

---

## Roadmap

Planned improvements:

* additional model backends
* automated benchmark datasets
* richer evaluation metrics
* AWS batch benchmarking
* result visualization

---

## License

MIT License

---

## Author

Bill Worthington

Software Engineer | Data Engineering | AI Benchmarking
