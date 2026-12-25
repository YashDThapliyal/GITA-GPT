# Contributing to GITA-GPT

Thanks for your interest in improving GITA-GPT. Bug reports, fixes, and ideas are all welcome.

## Reporting a problem

Open an issue and include:

- what you asked or did
- what you expected and what happened instead
- your Python version and operating system

Never paste your `GROQ_API_KEY` into an issue.

## Setting up

```bash
git clone https://github.com/YashDThapliyal/GITA-GPT.git
cd GITA-GPT
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
```

## Making a change

1. Create a branch from `main`.
2. Write a failing test for the behaviour you want, then make it pass.
3. Run the checks:

   ```bash
   pytest
   ruff check .
   ruff format .
   ```

4. Open a pull request describing what changed and why.

CI runs the same checks on every pull request.

## Guidelines

- Keep modules small and focused; `gita_gpt/` is organised by responsibility.
- Prefer immutable data (frozen dataclasses, tuples) and type-annotate every function.
- Tests must not call Groq or download models. Use the doubles in `tests/conftest.py`.
- Never return raw exception text to API clients. Add a case to `gita_gpt/api_errors.py` instead.
- Use conventional commit prefixes: `feat`, `fix`, `refactor`, `docs`, `test`, `chore`, `perf`, `ci`.

## Good first contributions

- Additional translations or original Sanskrit text alongside each verse
- Streaming answers to the browser
- Retrieval evaluation: a small set of questions with the verses that should be found
