# digraph-digraph

## Overview

Directory-based community: biosteam/digraph

- **Size**: 28 nodes
- **Cohesion**: 0.1355
- **Dominant Language**: python

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| add_node_tooltips | Function | /media/smh/d/4-latex/2-MDPHDS/codespace/biosteam/.worktrees/feature-thermo-components/biosteam/digraph/digraph.js | 2-8 |
| PenWidth | Class | /media/smh/d/4-latex/2-MDPHDS/codespace/biosteam/.worktrees/feature-thermo-components/biosteam/digraph/digraph.py | 50-70 |
| __init__ | Function | /media/smh/d/4-latex/2-MDPHDS/codespace/biosteam/.worktrees/feature-thermo-components/biosteam/digraph/digraph.py | 52-61 |
| __call__ | Function | /media/smh/d/4-latex/2-MDPHDS/codespace/biosteam/.worktrees/feature-thermo-components/biosteam/digraph/digraph.py | 63-67 |
| __repr__ | Function | /media/smh/d/4-latex/2-MDPHDS/codespace/biosteam/.worktrees/feature-thermo-components/biosteam/digraph/digraph.py | 69-70 |
| sort_streams | Function | /media/smh/d/4-latex/2-MDPHDS/codespace/biosteam/.worktrees/feature-thermo-components/biosteam/digraph/digraph.py | 75-76 |
| has_path | Function | /media/smh/d/4-latex/2-MDPHDS/codespace/biosteam/.worktrees/feature-thermo-components/biosteam/digraph/digraph.py | 78-79 |
| blank_digraph | Function | /media/smh/d/4-latex/2-MDPHDS/codespace/biosteam/.worktrees/feature-thermo-components/biosteam/digraph/digraph.py | 81-90 |
| get_section_inlets_and_outlets | Function | /media/smh/d/4-latex/2-MDPHDS/codespace/biosteam/.worktrees/feature-thermo-components/biosteam/digraph/digraph.py | 92-102 |
| minimal_digraph | Function | /media/smh/d/4-latex/2-MDPHDS/codespace/biosteam/.worktrees/feature-thermo-components/biosteam/digraph/digraph.py | 105-129 |
| surface_digraph | Function | /media/smh/d/4-latex/2-MDPHDS/codespace/biosteam/.worktrees/feature-thermo-components/biosteam/digraph/digraph.py | 132-150 |
| extend_surface_units | Function | /media/smh/d/4-latex/2-MDPHDS/codespace/biosteam/.worktrees/feature-thermo-components/biosteam/digraph/digraph.py | 153-211 |
| digraph_from_units | Function | /media/smh/d/4-latex/2-MDPHDS/codespace/biosteam/.worktrees/feature-thermo-components/biosteam/digraph/digraph.py | 213-253 |
| digraph_from_system | Function | /media/smh/d/4-latex/2-MDPHDS/codespace/biosteam/.worktrees/feature-thermo-components/biosteam/digraph/digraph.py | 255-266 |
| update_digraph_from_path | Function | /media/smh/d/4-latex/2-MDPHDS/codespace/biosteam/.worktrees/feature-thermo-components/biosteam/digraph/digraph.py | 269-307 |
| digraph_from_units_and_connections | Function | /media/smh/d/4-latex/2-MDPHDS/codespace/biosteam/.worktrees/feature-thermo-components/biosteam/digraph/digraph.py | 309-312 |
| fill_info_from_path | Function | /media/smh/d/4-latex/2-MDPHDS/codespace/biosteam/.worktrees/feature-thermo-components/biosteam/digraph/digraph.py | 314-340 |
| get_unit_names | Function | /media/smh/d/4-latex/2-MDPHDS/codespace/biosteam/.worktrees/feature-thermo-components/biosteam/digraph/digraph.py | 342-365 |
| update_digraph_from_units_and_connections | Function | /media/smh/d/4-latex/2-MDPHDS/codespace/biosteam/.worktrees/feature-thermo-components/biosteam/digraph/digraph.py | 367-368 |
| get_all_connections | Function | /media/smh/d/4-latex/2-MDPHDS/codespace/biosteam/.worktrees/feature-thermo-components/biosteam/digraph/digraph.py | 370-399 |
| add_connection | Function | /media/smh/d/4-latex/2-MDPHDS/codespace/biosteam/.worktrees/feature-thermo-components/biosteam/digraph/digraph.py | 401-473 |
| add_connections | Function | /media/smh/d/4-latex/2-MDPHDS/codespace/biosteam/.worktrees/feature-thermo-components/biosteam/digraph/digraph.py | 475-502 |
| key | Function | /media/smh/d/4-latex/2-MDPHDS/codespace/biosteam/.worktrees/feature-thermo-components/biosteam/digraph/digraph.py | 489-495 |
| fix_valve_symbol_in_svg_output | Function | /media/smh/d/4-latex/2-MDPHDS/codespace/biosteam/.worktrees/feature-thermo-components/biosteam/digraph/digraph.py | 504-541 |
| inject_javascript | Function | /media/smh/d/4-latex/2-MDPHDS/codespace/biosteam/.worktrees/feature-thermo-components/biosteam/digraph/digraph.py | 543-601 |
| display_digraph | Function | /media/smh/d/4-latex/2-MDPHDS/codespace/biosteam/.worktrees/feature-thermo-components/biosteam/digraph/digraph.py | 603-622 |
| save_digraph | Function | /media/smh/d/4-latex/2-MDPHDS/codespace/biosteam/.worktrees/feature-thermo-components/biosteam/digraph/digraph.py | 624-651 |
| finalize_digraph | Function | /media/smh/d/4-latex/2-MDPHDS/codespace/biosteam/.worktrees/feature-thermo-components/biosteam/digraph/digraph.py | 653-669 |

## Execution Flows

- **minimal_digraph** (criticality: 0.50, depth: 5)
- **surface_digraph** (criticality: 0.49, depth: 5)
- **digraph_from_system** (criticality: 0.45, depth: 2)

## Dependencies

### Outgoing

- `append` (23 edge(s))
- `set` (13 edge(s))
- `join` (12 edge(s))
- `attr` (10 edge(s))
- `isempty` (8 edge(s))
- `len` (8 edge(s))
- `add` (8 edge(s))
- `remove` (8 edge(s))
- `isa` (6 edge(s))
- `split` (5 edge(s))
- `pipe` (5 edge(s))
- `sum` (5 edge(s))
- `str` (4 edge(s))
- `edge` (4 edge(s))
- `items` (4 edge(s))

### Incoming

- `/media/smh/d/4-latex/2-MDPHDS/codespace/biosteam/.worktrees/feature-thermo-components/biosteam/digraph/digraph.py` (24 edge(s))
- `/media/smh/d/4-latex/2-MDPHDS/codespace/biosteam/.worktrees/feature-thermo-components/biosteam/digraph/digraph.js` (1 edge(s))
