# fitting_tree.json — Frontend Data Contract

## Overview

`fitting_tree.json` is produced by running:

```
python fitting_tree/build_tree.py
```

It reads the `F_Fitting_Structure` table from Oracle and writes a hierarchical JSON tree intended for a UI tree panel. The root of the file is a JSON array of `GroupNode` objects. There are two node types — `GroupNode` and `FittingNode` — distinguished by a `type` discriminator field.

## Node Types

### GroupNode

Represents a named grouping level in the hierarchy (maps to L1–L6 columns in Oracle).

| Field | Type | Constraints |
|---|---|---|
| `type` | `"group"` | literal discriminator |
| `name` | `string` | non-empty; ordered by database row order |
| `fittingCount` | `integer` | total fitting descendants; always ≥ 1 |
| `children` | `array` | mix of `GroupNode` and `FittingNode`; never empty |

### FittingNode

Represents a single fitting record (maps to one row in `F_Fitting_Structure`).

| Field | Type | Constraints |
|---|---|---|
| `type` | `"fitting"` | literal discriminator |
| `name` | `string` | non-empty; sourced from `fit_position` column |
| `fittingStructureId` | `integer` | Oracle primary key; unique across the file |
| `description` | `string \| null` | nullable; sourced from `description` column |

## Structure Constraints

- **Max depth:** 6 levels (L1–L6). The root array is depth 0; each `GroupNode.children` adds one level.
- **Ordering:** Nodes appear in the order their source rows were returned by Oracle. No sort is applied.
- **fittingCount:** Counts all `FittingNode` descendants recursively, not just direct children.
- **Empty groups:** Cannot occur. A `GroupNode` exists only if at least one fitting row maps through it.

## Example

```json
[
  {
    "type": "group",
    "name": "Fuel System",
    "fittingCount": 2,
    "children": [
      {
        "type": "group",
        "name": "Pump Assembly",
        "fittingCount": 2,
        "children": [
          {
            "type": "fitting",
            "name": "FIT_01",
            "fittingStructureId": 1001,
            "description": "Fuel Pump Mounting"
          },
          {
            "type": "fitting",
            "name": "FIT_02",
            "fittingStructureId": 1002,
            "description": null
          }
        ]
      }
    ]
  }
]
```

## TypeScript Types

```ts
export interface FittingNode {
  type: "fitting";
  name: string;
  fittingStructureId: number;
  description: string | null;
}

export interface GroupNode {
  type: "group";
  name: string;
  fittingCount: number;
  children: (GroupNode | FittingNode)[];
}

export type FittingTree = GroupNode[];
```

## JSON Schema (draft-07)

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "$id": "fitting_tree",
  "type": "array",
  "items": { "$ref": "#/definitions/GroupNode" },
  "definitions": {
    "GroupNode": {
      "type": "object",
      "required": ["type", "name", "fittingCount", "children"],
      "additionalProperties": false,
      "properties": {
        "type": { "const": "group" },
        "name": { "type": "string", "minLength": 1 },
        "fittingCount": { "type": "integer", "minimum": 1 },
        "children": {
          "type": "array",
          "minItems": 1,
          "items": {
            "oneOf": [
              { "$ref": "#/definitions/GroupNode" },
              { "$ref": "#/definitions/FittingNode" }
            ]
          }
        }
      }
    },
    "FittingNode": {
      "type": "object",
      "required": ["type", "name", "fittingStructureId", "description"],
      "additionalProperties": false,
      "properties": {
        "type": { "const": "fitting" },
        "name": { "type": "string", "minLength": 1 },
        "fittingStructureId": { "type": "integer" },
        "description": { "type": ["string", "null"] }
      }
    }
  }
}
```
