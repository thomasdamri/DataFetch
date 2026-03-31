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
