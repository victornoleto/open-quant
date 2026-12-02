# Testing

- pytest, one `tests/` folder per module or study. New behaviour starts with a failing test.
- Tests run offline and on temporary databases (`tmp_path` + `OPEN_QUANT_DB`); fixture files are generated
  inside the test, never read from another repository.
- `uv run pytest <module>/tests` is green before every commit that touches that module.
