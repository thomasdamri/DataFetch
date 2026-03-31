# DataFetch — fitting_tree

## Project

Reads `F_Fitting_Structure` from Oracle, writes hierarchical `fitting_tree.json` for a UI tree panel.

## Structure

- `fitting_tree/db.py` — Oracle connection + row fetch
- `fitting_tree/build_tree.py` — hierarchy builder + CLI entry (`python fitting_tree/build_tree.py`)
- `fitting_tree/tests/test_tree_builder.py` — 6 pytest tests (no DB required)

## Commands

- `pytest -v` — run all tests from repo root
- `python fitting_tree/build_tree.py` — fetch from DB and write `fitting_tree.json` to repo root

## DB Connection (env vars)

`DB_HOST`, `DB_USER`, `DB_PASSWORD`, `DB_SERVICE` required; `DB_PORT` defaults to 1521.

## Key Convention

Oracle column names → lowercased by `fetch_rows()` (e.g. `fittingstructureid`, `l1_name`).
Intermediate tree uses camelCase output keys (e.g. `fittingStructureId`).
