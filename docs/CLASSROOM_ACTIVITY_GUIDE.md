# Classroom Activity Framework (1.0 Alpha 3)

An activity is an ordinary editable topology with embedded instructions and weighted objectives. Students receive immediate formative feedback without leaving the simulator. Regular labs still open normally.

## Student workflow

1. Open lab 72, 73 or 74 from the welcome browser's Classroom activities category. The activity dock opens in Student view.
2. Read the instructions and configure the topology using the usual device inspector, dialogs and console.
3. Select **Check objectives**. Each objective is marked PASS or Not yet; the score is the sum of passed objective points.
4. Repair the configuration and check again. An edit clears old results, including undo/redo. Reopening also clears results.
5. Save your project under your own filename. Enter your name (optional), then select Export completion report. Submit both files to the instructor.

Each check runs against a separate configuration-only simulation. Live packet playback, runtime counters and cached protocol state are not touched. IPv4 ping checks renew DHCP hosts on that disposable simulator. A DHCP lease check requests a fresh lease on the named client. Results describe configuration, not the state of an earlier console session. No traffic leaves the program.

## Instructor workflow

1. Create or open a topology, preferably a known working solution.
2. Open Teaching > Classroom activity, then choose Instructor view.
3. Choose Create / edit activity. Add a title, instructions and 1–50 objectives. Each has a student-facing label, check type, device, interface where applicable, expected value and 1–100 points.
4. Check the complete solution. Introduce intentional faults for the starter project, then recheck. Save the starter separately from the solution. Reopening starts in Student view.
5. Distribute the starter file. Review the submitted project and rerun checks against your own original criteria; the report alone is not proof of completion.

Activity editing is undoable, included in recovery, and saved in format 11. Older formats 1–10 open without activity metadata. No changes to networking protocols.

## Available checks

| Check | Expected value |
| --- | --- |
| IPv4 interface address | Address and prefix, e.g. 192.168.1.10/24 |
| IPv4 default gateway | IPv4 gateway address |
| IPv6 interface address | Address and prefix, e.g. 2001:db8::10/64 |
| IPv6 default gateway | IPv6 gateway address |
| Switch access VLAN | VLAN ID 1–4094; a trunk is not an access port |
| Interface enabled | true or false (includes parent interface state) |
| IPv4 static route | Destination/prefix and next hop, separated by a space; selected outgoing interface |
| IPv4 reachability | Destination IPv4 address (one simulated echo) |
| IPv6 reachability | Unscoped non-link-local IPv6 destination (one simulated echo) |
| Client address mode | dhcp or static |
| Obtain DHCP lease | Expected IPv4 network/prefix |

Checks target durable device/interface IDs, not display names. Deleted targets fail their checks rather than preventing project loading. Address and route checks compare configuration; use reachability objectives as separate evidence of functional behavior.

## Bundled activities

| Lab | Task | Initial score | Solved score |
| --- | --- | ---: | ---: |
| 72 | Repair PC 2's IPv4 address | 0/100 | 100/100 |
| 73 | Add Router 2's missing return route | 0/100 | 100/100 |
| 74 | Restore PC 2's access VLAN and dual-stack connectivity | 0/100 | 100/100 |

## Scope and assessment integrity

Student and instructor views are presentation modes, not authenticated roles. Instructor view exposes check details and allows editing; the project JSON also contains the criteria. Reports are plain text, include a configuration fingerprint and UTC time, and are not digitally signed. A fingerprint helps identify the configuration assessed but does not authenticate a student or prevent tampering. This is intended for practice and formative feedback, not secure exams or automated gradebook integration. No external scripts, custom executable expressions, network access, LMS integration or automatic submission are supported. Results are not saved in projects.
