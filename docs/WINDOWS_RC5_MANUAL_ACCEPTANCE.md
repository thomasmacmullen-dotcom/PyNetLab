# RC5 Controlled Evaluation: manual Windows acceptance

**Evaluation only. Public binary distribution HOLD.**

Candidate: PyNetLab-1.0.0-Windows-x64-Installer-RC5-Controlled-Evaluation.exe
SHA-256: `083d3a1b599030390c56abc4fb9532ce44c4cfffb9a8421006cfc0cb3ec54521`

Obtain the evaluation installer from the successful
[Stage D2 Actions run](https://github.com/thomasmacmullen-dotcom/PyNetLab/actions/runs/51110131959).
Extract the download and confirm the actual EXE hash with PowerShell:

```powershell
Get-FileHash .\PyNetLab-1.0.0-Windows-x64-Installer-RC5-Controlled-Evaluation.exe -Algorithm SHA256
```

The hash must match exactly. This is an unsigned evaluation artifact;
do not disable Windows security features or institutional protections.
Test only where installation is permitted. Windows 10 or 11 x64,
Microsoft Visual C++ v14 x64 runtime 14.44.35207 or newer is required;
the installer does not bundle or install it. Use Microsoft's official
runtime distribution if needed.

## Acceptance record

Use the [Stage E2 test record](WINDOWS_RC5_STAGE_E2_TEST_RECORD.md) for read-only
PowerShell preflight, test-by-test observations, a clean-VM matrix and a
maintainer report. Record actual results only. The test record starts with
NOT RUN entries and does not itself complete E2.

## Maintainer desktop acceptance

| Check | Expected result | Result |
| --- | --- | --- |
| Verify SHA-256 | Matches the exact candidate above | Pending |
| Run as normal user | Clean install without elevation; RC5-named folder separate from RC4 | Pending |
| Start Menu | RC5 shortcut launches the application | Pending |
| Startup without Python/Qt developer environment | Main UI loads; no missing DLL errors | Pending |
| Version and branding | PyNetLab 1.0.0 | Pending |
| Labs | 76 examples listed; open several representative IPv4, IPv6, DHCP, STP and routing labs | Pending |
| IPv4/IPv6 | Representative ping and network operations work | Pending |
| Help and workbook | Guides/workbook and keyboard instructions available | Pending |
| Save/reopen | Working project opens, saves under Documents or test folder, and reopens | Pending |
| Uninstall | RC5 app and shortcut removed; separately saved project and RC4 preserved | Pending |
| Reinstall if desired | No unexpected leftovers or loss of outside files | Pending |

Record Windows version, architecture, runtime version, exact installer hash,
date, test observations, and any error screenshots. A failed check is
a blocker for acceptance. Do not mark unperformed items as passed.

## Separate disposable Windows VM checks

Do not uninstall a shared system runtime on a real teaching machine just
to simulate a prerequisite failure. In disposable Windows 10 and Windows 11
x64 environments, verify clean install with the valid runtime; missing,
older and x86-only runtime rejection; standard-user installation;
repeat-install behavior; intact student data; and clean uninstall.
Document the actual observed results separately.

## Still required before a public installer

[Stage E1](WINDOWS_RC5_STAGE_E.md) passed the actual RC5 native replacement
experiment. Finalize corresponding source/replacement/relinking instructions,
review all applicable
third-party notices and source delivery, confirm distribution rights and
prerequisite policy, obtain qualified licensing review tied to the exact
release hash, and secure maintainer approval. The Windows installer remains
evaluation-only. The source companion is temporary evaluation evidence.
