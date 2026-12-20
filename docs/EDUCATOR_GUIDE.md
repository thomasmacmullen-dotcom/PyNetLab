# Educator guide

Use the [lab catalog](LAB_CATALOG.md) to select exercises from the 76 supplied projects. Ask students to predict, test, inspect evidence, change one variable and explain the result. Assess the reasoning and configuration, not just successful connectivity. Use starter copies so original labs remain unchanged. Lab 20 covers switching and routing, 46 integrates network services and transport, and 67 integrates OSPF with algorithm evidence. The GUI dashboards are runtime snapshots, not live network captures.


## Graphical configuration and operational monitoring

Select a router or switch and click **Advanced configuration** in the device inspector. All tabs are staged together; select OK to validate and commit, or Cancel to discard. ACL rules are processed in the displayed relative order for each ACL number. Standard ACL rows use action, source and wildcard only; extended ACLs additionally specify protocol, destination and optional conditions such as `eq 443` or `range 1024 2048`. An empty address means any; an empty wildcard with an explicit IPv4 address means a host. Use the dedicated ACL bindings tab to attach rules to interfaces.

Open **Teaching → Security and routing status** for a modeless read-only dashboard. Select a router or switch and run traffic in the console; the dashboard updates automatically while visible. Existing console operations still manage clears, sticky-MAC saving and port recovery. Save the topology to retain policy configuration; learned bindings, translations, sessions and counters remain runtime-only. See the lab catalog for graphical activities using labs 52, 55, 61, 63 and 64.

## Interactive Dijkstra explorer

Use **Teaching → Dijkstra algorithm explorer** to walk through the actual OSPF Dijkstra calculation from a selected source. Start with distance zero at the source and infinity for other routers. Each Next action settles the lowest tentative distance and evaluates its outgoing edges; use the relaxation table to explain updates and non-improving comparisons. Green indicates settled nodes and their predecessor relationships; amber indicates tentative distances and candidate edges; blue indicates the current settled router. The graph shows the eligible global area topology, while disconnected routers remain unreachable from the chosen root. Directed costs may differ, and parallel adjacencies are grouped in the drawing with individual edge costs visible in the relaxation table.

Have students change a link cost or toggle a link in the main window, then explicitly recalculate without closing the explorer. The comparison tab shows final distance differences for the same root and project. Export CSV to obtain a complete reproducible calculation history and final OSPF route candidates for grading or worksheets. Lab 67 offers five routers with multiple distance improvements. Existing labs 64–66 demonstrate simpler path choice, failure and VLAN adjacency.

## Instructional readiness resources

- [Student workbook](STUDENT_WORKBOOK.md): fourteen guided exercises.
- [Instructor workbook](INSTRUCTOR_WORKBOOK.md): expected outcomes and suggested rubric.
- [Curriculum map](CURRICULUM_MAP.md): all 76 labs and recommended sequence.
- [Classroom deployment and pilot checklist](CLASSROOM_DEPLOYMENT.md).
- [Keyboard and accessibility guide](ACCESSIBILITY.md).
