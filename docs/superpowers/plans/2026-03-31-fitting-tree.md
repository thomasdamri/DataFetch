# Fitting Tree Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Read `F_Fitting_Structure` from Oracle and write `fitting_tree.json` — a hierarchical JSON tree of engineering system groups and fitting leaves, suitable for a UI tree panel.

**Architecture:** `db.py` handles Oracle connection/fetch via `oracledb` (credentials from env vars). `build_tree.py` builds a dict-keyed intermediate tree from flat rows (deduplication is implicit via dict keys), converts to the final JSON shape with `fittingCount`, and writes `fitting_tree.json`. Tests call `build_intermediate_tree` and `convert_to_json_tree` directly with hardcoded row dicts — no DB required.

**Tech Stack:** Python 3, `oracledb`, `pytest`

---

## File Map

| File | Status | Responsibility |
|---|---|---|
| `fitting_tree/__init__.py` | Create | Package marker |
| `fitting_tree/db.py` | Create | Oracle connection + row fetch |
| `fitting_tree/build_tree.py` | Create | Tree builder + JSON export + CLI entry |
| `fitting_tree/tests/__init__.py` | Create | Package marker |
| `fitting_tree/tests/test_tree_builder.py` | Create | pytest tests for builder functions |
| `requirements.txt` | Create | Runtime + dev dependencies |
| `pyproject.toml` | Create | pytest path configuration |

---

## Task 1: Project Scaffold

**Files:**
- Create: `fitting_tree/__init__.py`
- Create: `fitting_tree/tests/__init__.py`
- Create: `requirements.txt`
- Create: `pyproject.toml`

- [ ] **Step 1: Create the package directories and empty init files**

Create `fitting_tree/__init__.py` (empty file — marks directory as a Python package):
```python
```

Create `fitting_tree/tests/__init__.py` (empty file):
```python
```

- [ ] **Step 2: Create `requirements.txt`**

```
oracledb>=2.0
pytest>=7.0
```

- [ ] **Step 3: Create `pyproject.toml`**

```toml
[tool.pytest.ini_options]
testpaths = ["fitting_tree/tests"]
```

- [ ] **Step 4: Install dependencies**

Run: `pip install -r requirements.txt`
Expected: oracledb and pytest installed with no errors.

- [ ] **Step 5: Verify pytest can be invoked**

Run: `pytest --collect-only`
Expected: `no tests ran` or `0 items` — no errors, just nothing collected yet.

- [ ] **Step 6: Commit**

```bash
git init
git add fitting_tree/__init__.py fitting_tree/tests/__init__.py requirements.txt pyproject.toml
git commit -m "chore: scaffold fitting_tree package structure"
```

---

## Task 2: Database Module

**Files:**
- Create: `fitting_tree/db.py`

- [ ] **Step 1: Create `fitting_tree/db.py`**

```python
"""
Oracle database connection and row fetching for F_Fitting_Structure.
Connection parameters are read from environment variables at runtime.
"""
import os

import oracledb


def get_connection():
    """Return an oracledb connection using env var credentials."""
    host = os.environ["DB_HOST"]
    port = int(os.environ.get("DB_PORT", 1521))
    user = os.environ["DB_USER"]
    password = os.environ["DB_PASSWORD"]
    service = os.environ["DB_SERVICE"]

    dsn = f"{host}:{port}/{service}"
    return oracledb.connect(user=user, password=password, dsn=dsn)


def fetch_rows(conn):
    """
    Fetch all rows from F_Fitting_Structure.

    Returns a list of dicts with lowercase column names, e.g.:
      [{"fittingstructureid": 1, "fit_position": "X", "l1_name": "Y", ...}, ...]
    """
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM F_Fitting_Structure")
    columns = [col[0].lower() for col in cursor.description]
    rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
    cursor.close()
    return rows
```

- [ ] **Step 2: Verify the module imports cleanly (no DB needed)**

Run: `python -c "from fitting_tree.db import get_connection, fetch_rows; print('ok')`
Expected: `ok`

- [ ] **Step 3: Commit**

```bash
git add fitting_tree/db.py
git commit -m "feat: add db module for Oracle connection and row fetch"
```

---

## Task 3: build_intermediate_tree — TDD

**Files:**
- Create: `fitting_tree/tests/test_tree_builder.py` (tests 1–4)
- Create: `fitting_tree/build_tree.py` (partial — `build_intermediate_tree` only)

- [ ] **Step 1: Write the four failing tests**

Create `fitting_tree/tests/test_tree_builder.py`:

```python
"""
Tests for the hierarchy-building logic in build_tree.py.
No database connection required — all tests use hardcoded row dicts.

Row dict keys match the lowercased Oracle column names returned by fetch_rows():
  fittingstructureid, fit_position, description, l1_name ... l6_name
"""
from fitting_tree.build_tree import build_intermediate_tree, convert_to_json_tree


def _row(fid, pos, desc, l1=None, l2=None, l3=None, l4=None, l5=None, l6=None):
    """Helper: build a row dict matching the shape returned by fetch_rows()."""
    return {
        "fittingstructureid": fid,
        "fit_position": pos,
        "description": desc,
        "l1_name": l1,
        "l2_name": l2,
        "l3_name": l3,
        "l4_name": l4,
        "l5_name": l5,
        "l6_name": l6,
    }


# --- Test 1: Single row with L1-L3 path ---

def test_single_row_nesting():
    rows = [_row(1, "FIT_01", "desc", l1="System A", l2="Sub B", l3="Part C")]
    tree = build_intermediate_tree(rows)

    assert "System A" in tree
    assert "Sub B" in tree["System A"]["_children"]
    assert "Part C" in tree["System A"]["_children"]["Sub B"]["_children"]
    fittings = tree["System A"]["_children"]["Sub B"]["_children"]["Part C"]["_fittings"]
    assert len(fittings) == 1
    assert fittings[0]["name"] == "FIT_01"


# --- Test 2: Shared L1+L2 path — group nodes must not be duplicated ---

def test_shared_path_no_duplication():
    rows = [
        _row(1, "FIT_01", "d1", l1="System A", l2="Sub B", l3="Part C"),
        _row(2, "FIT_02", "d2", l1="System A", l2="Sub B", l3="Part D"),
    ]
    tree = build_intermediate_tree(rows)

    # L1 and L2 groups each appear exactly once
    assert len(tree) == 1
    assert len(tree["System A"]["_children"]) == 1
    # Two distinct L3 groups under the shared L2
    assert len(tree["System A"]["_children"]["Sub B"]["_children"]) == 2


# --- Test 3: Multiple independent L1 branches ---

def test_multiple_branches():
    rows = [
        _row(1, "FIT_01", "d1", l1="System A"),
        _row(2, "FIT_02", "d2", l1="System B"),
    ]
    tree = build_intermediate_tree(rows)

    assert "System A" in tree
    assert "System B" in tree
    assert len(tree) == 2


# --- Test 4: NULL levels are skipped — fitting placed at deepest non-NULL group ---

def test_null_levels_ignored():
    # L4-L6 are NULL; fitting should land in the L3 group, not create L4+ groups
    rows = [_row(1, "FIT_01", "d", l1="L1", l2="L2", l3="L3")]
    tree = build_intermediate_tree(rows)

    l3_node = tree["L1"]["_children"]["L2"]["_children"]["L3"]
    assert len(l3_node["_children"]) == 0   # No spurious child groups
    assert len(l3_node["_fittings"]) == 1
```

- [ ] **Step 2: Run tests — verify they FAIL**

Run: `pytest fitting_tree/tests/test_tree_builder.py -v`
Expected: 4 errors — `ImportError: cannot import name 'build_intermediate_tree' from 'fitting_tree.build_tree'`

- [ ] **Step 3: Implement `build_intermediate_tree` in `fitting_tree/build_tree.py`**

```python
"""
Hierarchy builder: converts flat F_Fitting_Structure rows into a
hierarchical JSON tree for a UI tree panel.
"""
import json
import os


def build_intermediate_tree(rows):
    """
    Build a nested dict tree from flat fitting rows.

    Each row's L1–L6 columns (NULLs skipped) form a path of group names.
    The fitting (Fit_Position) is placed as a leaf on the deepest group node.

    Group deduplication is implicit: dict key lookup at each level either
    finds the existing node or creates a new one.

    Intermediate shape:
      {
        "Group Name": {
          "_children": { ... },       # nested sub-groups (same shape)
          "_fittings": [              # fittings belonging directly to this group
            {"name": ..., "fittingStructureId": ..., "description": ...}
          ]
        }
      }
    """
    root = {}

    for row in rows:
        # Collect non-NULL hierarchy levels L1 through L6
        levels = [row.get(f"l{i}_name") for i in range(1, 7)]
        path = [lvl for lvl in levels if lvl is not None]

        # Skip rows with no hierarchy information
        if not path:
            continue

        # Walk the path, creating group nodes that don't exist yet.
        # After the loop, leaf_node holds the deepest group node.
        current_children = root
        for level_name in path:
            if level_name not in current_children:
                current_children[level_name] = {"_children": {}, "_fittings": []}
            leaf_node = current_children[level_name]
            current_children = leaf_node["_children"]

        # Append the fitting to the deepest group node
        leaf_node["_fittings"].append({
            "name": row["fit_position"],
            "fittingStructureId": row["fittingstructureid"],
            "description": row["description"],
        })

    return root
```

- [ ] **Step 4: Run tests — verify they PASS**

Run: `pytest fitting_tree/tests/test_tree_builder.py::test_single_row_nesting fitting_tree/tests/test_tree_builder.py::test_shared_path_no_duplication fitting_tree/tests/test_tree_builder.py::test_multiple_branches fitting_tree/tests/test_tree_builder.py::test_null_levels_ignored -v`
Expected: 4 PASSED

- [ ] **Step 5: Commit**

```bash
git add fitting_tree/build_tree.py fitting_tree/tests/test_tree_builder.py
git commit -m "feat: implement build_intermediate_tree with TDD tests"
```

---

## Task 4: convert_to_json_tree — TDD

**Files:**
- Modify: `fitting_tree/tests/test_tree_builder.py` (add tests 5–6)
- Modify: `fitting_tree/build_tree.py` (add `convert_to_json_tree`)

- [ ] **Step 1: Add the two failing tests to `fitting_tree/tests/test_tree_builder.py`**

Append to the end of `fitting_tree/tests/test_tree_builder.py`:

```python
# --- Test 5: Fitting node has correct type, name, fittingStructureId, description ---

def test_fitting_node_fields():
    rows = [_row(1023, "FITTING_72_A", "Fuel Pump Mounting", l1="Fuel System")]
    tree = build_intermediate_tree(rows)
    json_tree = convert_to_json_tree(tree)

    # The Fuel System group should contain one fitting child
    fuel_system = json_tree[0]
    assert fuel_system["type"] == "group"
    assert fuel_system["name"] == "Fuel System"

    fitting = fuel_system["children"][0]
    assert fitting["type"] == "fitting"
    assert fitting["name"] == "FITTING_72_A"
    assert fitting["fittingStructureId"] == 1023
    assert fitting["description"] == "Fuel Pump Mounting"


# --- Test 6: fittingCount reflects total descendant fittings ---

def test_fitting_count():
    rows = [
        # Sub B has 1 fitting
        _row(1, "FIT_01", "d1", l1="System A", l2="Sub B"),
        # Sub C has 2 fittings
        _row(2, "FIT_02", "d2", l1="System A", l2="Sub C"),
        _row(3, "FIT_03", "d3", l1="System A", l2="Sub C"),
    ]
    tree = build_intermediate_tree(rows)
    json_tree = convert_to_json_tree(tree)

    system_a = json_tree[0]
    assert system_a["fittingCount"] == 3  # 1 + 2

    sub_b = next(c for c in system_a["children"] if c["name"] == "Sub B")
    assert sub_b["fittingCount"] == 1

    sub_c = next(c for c in system_a["children"] if c["name"] == "Sub C")
    assert sub_c["fittingCount"] == 2
```

- [ ] **Step 2: Run new tests — verify they FAIL**

Run: `pytest fitting_tree/tests/test_tree_builder.py::test_fitting_node_fields fitting_tree/tests/test_tree_builder.py::test_fitting_count -v`
Expected: 2 errors — `ImportError: cannot import name 'convert_to_json_tree'`

- [ ] **Step 3: Add `convert_to_json_tree` to `fitting_tree/build_tree.py`**

Append after `build_intermediate_tree` in `fitting_tree/build_tree.py`:

```python
def convert_to_json_tree(intermediate):
    """
    Recursively convert the intermediate dict tree to the final JSON list format.

    For each group node:
      - Recursively converts child groups (from "_children")
      - Converts fitting dicts (from "_fittings") to fitting nodes
      - Computes fittingCount = total fitting descendants (groups contribute
        their fittingCount; fitting nodes each contribute 1)

    Returns a list of group node dicts.
    """
    result = []

    for name, node in intermediate.items():
        # Recurse into child groups first
        child_groups = convert_to_json_tree(node["_children"])

        # Convert raw fitting dicts to final fitting node shape
        fitting_nodes = [
            {
                "type": "fitting",
                "name": f["name"],
                "fittingStructureId": f["fittingStructureId"],
                "description": f["description"],
            }
            for f in node["_fittings"]
        ]

        all_children = child_groups + fitting_nodes

        # Groups contribute their fittingCount; fittings each contribute 1
        fitting_count = sum(
            c["fittingCount"] if c["type"] == "group" else 1
            for c in all_children
        )

        result.append({
            "type": "group",
            "name": name,
            "fittingCount": fitting_count,
            "children": all_children,
        })

    return result
```

- [ ] **Step 4: Run all tests — verify all 6 PASS**

Run: `pytest fitting_tree/tests/test_tree_builder.py -v`
Expected:
```
test_single_row_nesting PASSED
test_shared_path_no_duplication PASSED
test_multiple_branches PASSED
test_null_levels_ignored PASSED
test_fitting_node_fields PASSED
test_fitting_count PASSED
6 passed
```

- [ ] **Step 5: Commit**

```bash
git add fitting_tree/build_tree.py fitting_tree/tests/test_tree_builder.py
git commit -m "feat: implement convert_to_json_tree with fittingCount and TDD tests"
```

---

## Task 5: main() and CLI Entry Point

**Files:**
- Modify: `fitting_tree/build_tree.py` (add imports and `main()`)

- [ ] **Step 1: Add imports and `main()` to the top and bottom of `fitting_tree/build_tree.py`**

The final `fitting_tree/build_tree.py` should look like this in full:

```python
"""
Hierarchy builder: converts flat F_Fitting_Structure rows into a
hierarchical JSON tree for a UI tree panel.

Run directly to fetch from the database and write fitting_tree.json:
  python fitting_tree/build_tree.py
"""
import json
import os

from fitting_tree.db import get_connection, fetch_rows


OUTPUT_FILE = "fitting_tree.json"


def build_intermediate_tree(rows):
    """
    Build a nested dict tree from flat fitting rows.

    Each row's L1–L6 columns (NULLs skipped) form a path of group names.
    The fitting (Fit_Position) is placed as a leaf on the deepest group node.

    Group deduplication is implicit: dict key lookup at each level either
    finds the existing node or creates a new one.

    Intermediate shape:
      {
        "Group Name": {
          "_children": { ... },       # nested sub-groups (same shape)
          "_fittings": [              # fittings belonging directly to this group
            {"name": ..., "fittingStructureId": ..., "description": ...}
          ]
        }
      }
    """
    root = {}

    for row in rows:
        # Collect non-NULL hierarchy levels L1 through L6
        levels = [row.get(f"l{i}_name") for i in range(1, 7)]
        path = [lvl for lvl in levels if lvl is not None]

        # Skip rows with no hierarchy information
        if not path:
            continue

        # Walk the path, creating group nodes that don't exist yet.
        # After the loop, leaf_node holds the deepest group node.
        current_children = root
        for level_name in path:
            if level_name not in current_children:
                current_children[level_name] = {"_children": {}, "_fittings": []}
            leaf_node = current_children[level_name]
            current_children = leaf_node["_children"]

        # Append the fitting to the deepest group node
        leaf_node["_fittings"].append({
            "name": row["fit_position"],
            "fittingStructureId": row["fittingstructureid"],
            "description": row["description"],
        })

    return root


def convert_to_json_tree(intermediate):
    """
    Recursively convert the intermediate dict tree to the final JSON list format.

    For each group node:
      - Recursively converts child groups (from "_children")
      - Converts fitting dicts (from "_fittings") to fitting nodes
      - Computes fittingCount = total fitting descendants (groups contribute
        their fittingCount; fitting nodes each contribute 1)

    Returns a list of group node dicts.
    """
    result = []

    for name, node in intermediate.items():
        # Recurse into child groups first
        child_groups = convert_to_json_tree(node["_children"])

        # Convert raw fitting dicts to final fitting node shape
        fitting_nodes = [
            {
                "type": "fitting",
                "name": f["name"],
                "fittingStructureId": f["fittingStructureId"],
                "description": f["description"],
            }
            for f in node["_fittings"]
        ]

        all_children = child_groups + fitting_nodes

        # Groups contribute their fittingCount; fittings each contribute 1
        fitting_count = sum(
            c["fittingCount"] if c["type"] == "group" else 1
            for c in all_children
        )

        result.append({
            "type": "group",
            "name": name,
            "fittingCount": fitting_count,
            "children": all_children,
        })

    return result


def main():
    """Fetch rows from Oracle, build the tree, and write fitting_tree.json."""
    conn = get_connection()
    try:
        rows = fetch_rows(conn)
    finally:
        conn.close()

    intermediate = build_intermediate_tree(rows)
    json_tree = convert_to_json_tree(intermediate)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(json_tree, f, indent=2)

    print(f"Written {len(json_tree)} top-level group(s) to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Verify existing tests still pass after adding imports**

Run: `pytest fitting_tree/tests/test_tree_builder.py -v`
Expected: 6 passed (the new import at the top of build_tree.py should not affect tests since tests don't call `main()`)

- [ ] **Step 3: Commit**

```bash
git add fitting_tree/build_tree.py
git commit -m "feat: add main() entry point and CLI runner"
```

---

## Task 6: Final Verification

- [ ] **Step 1: Run the full test suite**

Run: `pytest -v`
Expected:
```
fitting_tree/tests/test_tree_builder.py::test_single_row_nesting PASSED
fitting_tree/tests/test_tree_builder.py::test_shared_path_no_duplication PASSED
fitting_tree/tests/test_tree_builder.py::test_multiple_branches PASSED
fitting_tree/tests/test_tree_builder.py::test_null_levels_ignored PASSED
fitting_tree/tests/test_tree_builder.py::test_fitting_node_fields PASSED
fitting_tree/tests/test_tree_builder.py::test_fitting_count PASSED
6 passed
```

- [ ] **Step 2: (With DB access) Set env vars and run the script**

```bash
export DB_HOST=your-oracle-host
export DB_PORT=1521
export DB_USER=your-user
export DB_PASSWORD=your-password
export DB_SERVICE=your-service

python fitting_tree/build_tree.py
```

Expected: `Written N top-level group(s) to fitting_tree.json`

- [ ] **Step 3: Inspect the output**

```bash
python -c "
import json
with open('fitting_tree.json') as f:
    tree = json.load(f)
print('Top-level groups:', [n['name'] for n in tree])
print('First group fittingCount:', tree[0]['fittingCount'])
# Spot check leaf nodes are fittings
def find_first_fitting(nodes):
    for n in nodes:
        if n['type'] == 'fitting':
            return n
        found = find_first_fitting(n.get('children', []))
        if found:
            return found
first_fit = find_first_fitting(tree)
print('First fitting:', first_fit)
"
```

Expected: Top-level group names printed, a non-zero `fittingCount`, and a fitting node with `type`, `name`, `fittingStructureId`, `description`.

- [ ] **Step 4: Final commit**

```bash
git add .
git commit -m "chore: verify fitting_tree complete — all tests pass"
```
