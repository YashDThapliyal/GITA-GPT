# Changelog

## 2.0.0

### Changed
- Retrieval now works per verse (640 entries) instead of per chapter (18 entries), so answers cite the actual verses.
- Similarity scores use cosine distance and are always between 0 and 100.
- The vector index is built automatically on first start. Chroma Cloud credentials are no longer needed.
- The backend is split into the `gita_gpt` package, with `api.py` as a thin entry point.
- The server starts without `GROQ_API_KEY` and reports the missing key instead of crashing.
- CORS is off by default and configured with `CORS_ORIGINS`. The server binds to `127.0.0.1` unless `HOST` is set.

### Added
- Verse references and chapter titles in API responses and the UI.
- Input validation for questions (1-500 characters) and verse counts (1-10).
- Test suite, linting, and GitHub Actions CI.
- LICENSE, CONTRIBUTING guide, and this changelog.

### Fixed
- Error messages from the API now reach the browser instead of a generic fallback.
- Model output and verse text are escaped before being inserted into the page.
- Internal exception text is no longer returned to clients.
- A failed follow-up-question call no longer fails the whole answer.
- Bullet and numbered lists in answers render as proper lists.
- The default model is now `openai/gpt-oss-20b`; Groq retired `llama-3.1-8b-instant`.

### Removed
- `gita_data.json` (per-chapter data), the `/test` and `/api/test` routes, and the unused Streamlit and sentence-transformers dependencies.
