# fitting_tree Contract Validation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a JSON Schema validation test that machine-enforces the `fitting_tree.json` data contract against the output of `convert_to_json_tree`.

**Architecture:** Add `jsonschema` as a dev dependency. Extract the JSON Schema from the spec doc into a standalone file at `fitting_tree/contract.py` (as a Python dict constant). Add a pytest test that validates a representative tree against the schema, catching any future regressions.

**Tech Stack:** Python, pytest, jsonschema (draft-07)

---

## File Map

| Action | Path | Responsibility |
|---|---|---|
| Modify | `requirements.txt` | Add `jsonschema>=4.0` |
| Create | `fitting_tree/contract.py` | Schema constant `FITTING_TREE_SCHEMA` |
| Modify | `fitting_tree/tests/test_tree_builder.py` | Add schema validation test |

---

### Task 1: Add jsonschema dependency

**Files:**
- Modify: `requirements.txt`

- [ ] **Step 1: Add jsonschema to requirements.txt**

Open `requirements.txt`. It currently reads:
```
oracledb>=2.0
pytest>=7.0
```

Change it to:
```
oracledb>=2.0
pytest>=7.0
jsonschema>=4.0
```

- [ ] **Step 2: Install the dependency**

Run:
```
pip install jsonschema>=4.0
```

Expected: installs without errors.

- [ ] **Step 3: Commit**

```bash
git add requirements.txt
git commit -m "chore: add jsonschema dependency for contract validation"
```

---

### Task 2: Create the schema constant module

**Files:**
- Create: `fitting_tree/contract.py`

- [ ] **Step 1: Create `fitting_tree/contract.py`**

Create the file with the following content exactly:

```python
"""
JSON Schema (draft-07) for fitting_tree.json.

Source of truth: docs/superpowers/specs/2026-03-31-fitting-tree-data-contract-design.md
"""

FITTING_TREE_SCHEMA = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "$id": "fitting_tree",
    "type": "array",
    "items": {"$ref": "#/definitions/GroupNode"},
    "definitions": {
        "GroupNode": {
            "type": "object",
            "required": ["type", "name", "fittingCount", "children"],
            "additionalProperties": False,
            "properties": {
                "type": {"const": "group"},
                "name": {"type": "string", "minLength": 1},
                "fittingCount": {"type": "integer", "minimum": 1},
                "children": {
                    "type": "array",
                    "minItems": 1,
                    "items": {
                        "oneOf": [
                            {"$ref": "#/definitions/GroupNode"},
                            {"$ref": "#/definitions/FittingNode"},
                        ]
                    },
                },
            },
        },
        "FittingNode": {
            "type": "object",
            "required": ["type", "name", "fittingStructureId", "description"],
            "additionalProperties": False,
            "properties": {
                "type": {"const": "fitting"},
                "name": {"type": "string", "minLength": 1},
                "fittingStructureId": {"type": "integer"},
                "description": {"type": ["string", "null"]},
            },
        },
    },
}
```

- [ ] **Step 2: Verify the module imports cleanly**

Run:
```
python -c "from fitting_tree.contract import FITTING_TREE_SCHEMA; print('OK')"
```

Expected output: `OK`

- [ ] **Step 3: Commit**

```bash
git add fitting_tree/contract.py
git commit -m "feat: add FITTING_TREE_SCHEMA contract constant"
```

---

### Task 3: Add contract validation test

**Files:**
- Modify: `fitting_tree/tests/test_tree_builder.py`

- [ ] **Step 1: Write the failing test**

Add the following import at the top of `fitting_tree/tests/test_tree_builder.py`, after the existing import:

```python
import jsonschema
from fitting_tree.contract import FITTING_TREE_SCHEMA
```

Then append this test at the bottom of the file:

```python
# --- Test 7: Output validates against the JSON Schema contract ---

def test_output_validates_against_contract():
    rows = [
        # Two fittings under shared groups — exercises GroupNode and FittingNode shapes
        _row(1001, "FIT_01", "Fuel Pump Mounting", l1="Fuel System", l2="Pump Assembly"),
        _row(1002, "FIT_02", None, l1="Fuel System", l2="Pump Assembly"),
        # A fitting with a null description tests the nullable field
        _row(2001, "FIT_03", "Bracket", l1="Structural"),
    ]
    tree = build_intermediate_tree(rows)
    json_tree = convert_to_json_tree(tree)

    # Should raise jsonschema.ValidationError if the contract is violated
    jsonschema.validate(instance=json_tree, schema=FITTING_TREE_SCHEMA)
```

- [ ] **Step 2: Run the new test to verify it fails (TDD red)**

Run:
```
pytest fitting_tree/tests/test_tree_builder.py::test_output_validates_against_contract -v
```

Expected: FAIL — `jsonschema` not yet imported or `FITTING_TREE_SCHEMA` not yet present (if Tasks 1–2 not done), or PASS immediately if they are done. If it passes immediately, proceed — the test is valid; the implementation was already correct.

- [ ] **Step 3: Run the full test suite**

Run:
```
pytest -v
```

Expected: all 7 tests pass.

- [ ] **Step 4: Commit**

```bash
git add fitting_tree/tests/test_tree_builder.py
git commit -m "test: validate convert_to_json_tree output against JSON Schema contract"
```

---

## Done

At completion, `pytest -v` passes 7 tests. The data contract is machine-enforced: any future change to the output shape that violates the spec will fail `test_output_validates_against_contract`.
