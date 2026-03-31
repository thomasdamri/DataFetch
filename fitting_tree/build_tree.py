"""
Hierarchy builder: converts flat F_Fitting_Structure rows into a
hierarchical JSON tree for a UI tree panel.

Run directly to fetch from the database and write fitting_tree.json:
  python fitting_tree/build_tree.py
"""
import json
import os

from fitting_tree.db import get_connection, fetch_rows


OUTPUT_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "fitting_tree.json")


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

    Returns a list of group node dicts. Returns [] when intermediate is empty.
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
