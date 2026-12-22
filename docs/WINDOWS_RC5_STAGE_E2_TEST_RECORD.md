# RC5 Stage E2: acceptance test record

**Evaluation only. No public binary redistribution.**

Candidate: `PyNetLab-1.0.0-Windows-x64-Installer-RC5-Controlled-Evaluation.exe`

Expected installer SHA-256: `083d3a1b599030390c56abc4fb9532ce44c4cfffb9a8421006cfc0cb3ec54521`

[Download exact RC5 installer artifact (Stage D2)](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/51110131959/artifacts/17573315015).

Keep this record local until completed. Copy it once per actual test environment.
Record **PASS**, **FAIL**, **NOT RUN**, or **N/A** with reasons. A pending test
is not a pass. Do not include computer names, user names, student data or
personal file paths in any shared record. Never change security settings or
remove a shared runtime from a production machine to simulate a failure.

## A. Environment and integrity record

From the extracted installer directory, open **64-bit Windows PowerShell**
as a normal user. These commands inspect only; they do not alter settings,
install software, or uninstall anything.

```powershell
$installer = '.\PyNetLab-1.0.0-Windows-x64-Installer-RC5-Controlled-Evaluation.exe'
(Get-FileHash -LiteralPath $installer -Algorithm SHA256).Hash
Get-CimInstance Win32_OperatingSystem |
  Select-Object Caption, Version, BuildNumber, OSArchitecture
Get-CimInstance Win32_Processor | Select-Object Architecture
$rt = 'HKLM:\SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64'
if (Test-Path $rt) {
    Get-ItemProperty $rt | Select-Object Installed, Major, Minor, Bld, Version
} else {
    'x64 runtime registry key absent'
}
```

CPU architecture code 9 means x64; code 12 means ARM64.
The installer requires an installed x64 v14 runtime, registry version
14.44.35207 or compatible newer v14, plus its five expected native DLLs.
Use the official Microsoft prerequisite if installation is permitted;
do not substitute files or bypass the check.

- Test date:
- Environment (desktop / clean Windows 10 VM / clean Windows 11 VM):
- Windows edition, version and build:
- CPU architecture:
- x64 runtime installed/version:
- Actual SHA-256:
- Account type (normal user / administrator):
- Prior RC4/RC5 installed? (yes/no):
- Notes:

If the installer hash differs, stop. Do not run it. If the runtime is
missing or below the required version on a normal desktop, follow the
installer's prerequisite message; do not weaken Windows protections.

## B. Desktop/valid-runtime functional checks

Test on the actual intended Windows system with the valid runtime.
Use a new disposable project folder outside the installer directory.
If an earlier RC4 exists, record whether it remains intact. If there is
no RC4 installation, mark the coexistence part N/A, not PASS.

| ID | Action and expected result | Result | Observations |
| --- | --- | --- | --- |
| E2-01 | Exact installer SHA-256 matches | NOT RUN | |
| E2-02 | Normal-user installation in `%LOCALAPPDATA%\Programs\PyNetLab RC5 Controlled Evaluation`; no administrator prompt | NOT RUN | |
| E2-03 | Launch from RC5 Start Menu shortcut; main interface opens without missing DLL or external Python/Qt requirement | NOT RUN | |
| E2-04 | About / branding shows PyNetLab 1.0.0; RC5 installer is clearly evaluation-only | NOT RUN | |
| E2-05 | Lab browser lists 76 examples; open representative IPv4, IPv6, DHCP, STP, and routing labs | NOT RUN | |
| E2-06 | Run representative IPv4 and IPv6 pings and a network operation; observe expected results | NOT RUN | |
| E2-07 | Open the guides and workbook viewer; confirm they render | NOT RUN | |
| E2-08 | Save a test project outside the installation folder, close it, and reopen it; confirm the contents remain intact | NOT RUN | |
| E2-09 | Close PyNetLab; repeat install to the same RC5 folder; launch again and reopen the saved project | NOT RUN | |
| E2-10 | Uninstall RC5; application and shortcuts are removed; saved project outside the installer folder survives | NOT RUN | |
| E2-11 | Verify separate RC4 installation is unchanged if present | NOT RUN | |

Named lab(s) and observed result(s):

Saved test project reopened and retained:

Errors/screenshots (redact personal information):

## C. Clean disposable VM prerequisite and acceptance matrix

For each Windows 10 and Windows 11 x64 environment, use separate snapshots
or fresh VMs for the runtime conditions. Run the same exact installer hash.
Do not simulate an older runtime by editing registry keys, replacing system
DLLs, or removing runtime components from a real desktop. Use legitimate,
verified runtime installations and snapshot isolation. If a condition cannot
be reproduced, record NOT RUN with the reason and leave that gate pending.

| Condition | Expected result | Windows 10 result/notes | Windows 11 result/notes |
| --- | --- | --- | --- |
| No x64 v14 runtime present | Installer rejects before installing app; tells user to obtain correct runtime separately | NOT RUN | NOT RUN |
| Older x64 v14 runtime | Installer rejects before installing app; no bundled runtime | NOT RUN | NOT RUN |
| x86 runtime only (no x64 runtime) | Installer rejects before installing app | NOT RUN | NOT RUN |
| Valid x64 v14 runtime | Installer runs from normal user account and launches without developer environment | NOT RUN | NOT RUN |
| Valid runtime functional checks (E2-01 through E2-11 as applicable) | App launches, labs work, save/reopen succeeds, repeat install and uninstall preserve user files | NOT RUN | NOT RUN |

For each VM, preserve Section A output and record installed runtime version,
exact observed message or installer outcome, and the relevant functional
check rows. Only report tested conditions. A clean acceptance run must
not rely on Python or Qt development packages being installed.

## D. Maintainer report

- Desktop E2 result:
- Windows 10 clean VM result:
- Windows 11 clean VM result:
- Failing or unperformed checks:
- Candidate SHA-256 matches:
- Reviewer notes:

Keep RC5 evaluation-only pending full E2 evidence, final E3 notices/source
and replacement/relinking review and explicit E4 release authorization.
