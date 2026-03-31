# Fitting Tree — Design Spec

**Date:** 2026-03-31
**Status:** Approved

---

## Context

The `F_Fitting_Structure` Oracle table stores engineering fitting data where each row encodes a full hierarchy path via L1–L6 name columns, ending with a `Fit_Position` (fitting). This script reads that table and produces a `fitting_tree.json` file — a hierarchical JSON structure suitable for rendering a UI tree (left panel of a diagram viewer). Group nodes represent systems/sub-systems; fitting nodes are the leaves.

---

## Project Structure

```
fitting_tree/
  __init__.py          (empty)
  db.py                 — Oracle connection + row fetch
  build_tree.py         — hierarchy builder + JSON export + CLI entry point
  tests/
    __init__.py          (empty)
    test_tree_builder.py — pytest tests, no DB required
fitting_tree.json        — output file (written to repo root)
```

---

## Database Connection (`db.py`)

Configuration is read exclusively from environment variables at runtime. No credentials in code.

| Env var | Default | Notes |
|---|---|---|
| `DB_HOST` | — | Required |
| `DB_PORT` | `1521` | Optional |
| `DB_USER` | — | Required |
| `DB_PASSWORD` | — | Required |
| `DB_SERVICE` | — | Required |

**Functions:**
- `get_connection() -> oracledb.Connection` — reads env vars, returns thin-mode connection
- `fetch_rows(conn) -> list[dict]` — executes `SELECT * FROM F_Fitting_Structure`, returns rows as dicts keyed by lowercase column name

---

## Hierarchy Builder (`build_tree.py`)

### Algorithm — dict-keyed intermediate tree

Each row is processed in sequence. The L1–L6 columns (skipping NULLs) form a path of group names. The fitting (`Fit_Position`) is appended as a leaf at the deepest non-NULL level.

**Intermediate tree shape** (internal, not written to file):

```python
{
  "Fuel System": {
    "_children": {
      "Pump Assembly": {
        "_children": {
          "Pump Mount": {
            "_children": {},
            "_fittings": [
              {
                "name": "FITTING_72_A",
                "fittingStructureId": 1023,
                "description": "Fuel Pump Mounting"
              }
            ]
          }
        },
        "_fittings": []
      }
    },
    "_fittings": []
  }
}
```

Group deduplication is implicit: dict key lookup at each level either finds the existing node or creates one. No explicit duplicate-checking needed.

### Functions

| Function | Signature | Purpose |
|---|---|---|
| `build_intermediate_tree` | `(rows: list[dict]) -> dict` | Core logic. Walk each row's L1–L6 path, inserting/finding group nodes, appending the fitting leaf. |
| `convert_to_json_tree` | `(intermediate: dict) -> list[dict]` | Recursive conversion to final JSON shape. Computes `fittingCount` bottom-up during traversal. |
| `main` | `() -> None` | Wires DB fetch → build → convert → write `fitting_tree.json`. |

### Final JSON node shapes

**Group node:**
```json
{
  "type": "group",
  "name": "Fuel System",
  "fittingCount": 4,
  "children": [ ... ]
}
```

**Fitting node:**
```json
{
  "type": "fitting",
  "name": "FITTING_72_A",
  "fittingStructureId": 1023,
  "description": "Fuel Pump Mounting"
}
```

### fittingCount

Computed recursively during `convert_to_json_tree`:
- Fitting node contributes `1`
- Group node's count = sum of all descendant fitting counts

---

## Data Flow

```
env vars
  └─ db.get_connection()
       └─ db.fetch_rows()  →  list[dict]
            └─ build_intermediate_tree()  →  nested dict
                 └─ convert_to_json_tree()  →  list[dict]
                      └─ json.dump()  →  fitting_tree.json
```

---

## Tests (`tests/test_tree_builder.py`)

Tests call `build_intermediate_tree` and `convert_to_json_tree` directly with hardcoded row dicts. No database, no mocking required.

| # | Test case | What it verifies |
|---|---|---|
| 1 | Single row with L1–L3 path | Correct nesting depth; fitting placed at leaf |
| 2 | Two rows sharing L1+L2, differing at L3 | L1 and L2 group nodes are not duplicated |
| 3 | Two rows in different L1 branches | Two separate top-level group nodes |
| 4 | Row with L4–L6 NULL | Fitting placed at L3, no empty group nodes created |
| 5 | Fitting node fields | `type`, `name`, `fittingStructureId`, `description` all correct |
| 6 | fittingCount | Group node count matches total descendant fittings |

---

## Verification

1. Set env vars (`DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_SERVICE`)
2. Run `python fitting_tree/build_tree.py` — `fitting_tree.json` should appear in the repo root
3. Inspect JSON: top-level array of group nodes, fittings at leaves, `fittingCount` values correct
4. Run `pytest fitting_tree/tests/` — all 6 tests pass without a DB connection
