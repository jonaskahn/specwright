# Develop

```sh
make lint        # Formatting, Ruff and repository validation
make test        # Runtime and skill-library tests
make console     # Console type-check and tests (Node 24 tests run in Docker)
```

`skills/_shared/` is the shared runtime; each skill ships a generated copy so it runs alone
(`make format vendor` writes the copies). The console source is in `console/`, tests and tools
in `tests/` and `workshop/`.
