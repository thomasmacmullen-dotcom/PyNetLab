# Keyboard and accessibility guide

PyNetLab is a graphical teaching simulator. Beginning with Beta 2, PyNetLab improves access to common workflows through named controls, text alternatives and keyboard-selectable topology elements. It is not a claim of WCAG conformance or complete screen-reader support.

## Keyboard workflow

- Tab / Shift+Tab: navigate controls. Arrow keys navigate list and combo boxes. Space activates a focused button or checkbox; Enter runs a command from the command field.
- File > Welcome and lab browser: search by number or topic; arrow through lab results and use Enter or the Open lab as working copy button.
- Edit > Select topology device: choose a device by name and ID without clicking the canvas. The inspector and Run as selector identify the selected device.
- Edit > Select topology link: choose a cable by its endpoints and interfaces, with enabled/disabled status; use the Toggle link menu action to change it.
- Edit > Focus console command: move to the console command field.
- Edit > Connect devices by name: choose two distinct devices and available interfaces using dialogs. No drag or canvas click required.
- Use the menu bar to access Teaching, Edit, File and Help. Help > Student workbook opens a modeless readable guide.
- Standard Save/Open and Undo/Redo shortcuts remain available. Current keyboard shortcut labels are shown in their menu items.

## Alternatives to visual evidence

Use Teaching > Network summary for a text description of interfaces, settings and links; the console and show commands reveal addresses and routing tables, and the playback event list labels event kinds rather than relying on color alone. Link descriptions and selection messages include endpoints and active/disabled states. Classroom activity outcomes have explicit PASS/Not yet/Unchecked text and numeric points. OSI field selection provides recorded values and numeric encodings. Subnet calculator labels network and host bit counts in text.

Students can export traces, CSV timelines, completion reports and configuration summaries. Instructors can accept textual evidence rather than screenshots. Font size follows the OS for most controls; the topology and some diagrams have visual limitations. Use the OS zoom/magnifier or textual alternative as needed.

## Known limitations and pilot review

Canvas drag/positioning, detailed diagrams and some specialized controls do not yet have complete screen-reader equivalents. Test keyboard traversal and assistive technologies on actual target systems; report obstacles with OS, build, exact workflow and expected behavior. Do not assume a successful automated GUI test verifies accessibility for every learner.
