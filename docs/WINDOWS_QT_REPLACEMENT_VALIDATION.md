# Qt replacement validation: review procedure

The RC3 source archive contains QtBase and QtSvg build and COIN metadata
and PySide's setup.py, create_wheels.py, coin_build_instructions.py, CI
instructions and dependency configuration. These are useful candidate
build inputs but not the wheel producer's recorded Windows build execution
or proof that the final wheels contain no additional changes.

The RC3 inventory identifies 17 Qt/PySide/Shiboken native library/binding
files, excluding the separately identified Microsoft files. A replacement
validation helper now selects the actual shipped Qt files from the original
runtime inventory. It copies the original application to a temporary
directory, verifies the originals against their SHA-256 records, substitutes
the independently rebuilt set, requires at least one changed hash, and
runs the packaged application in both Windows QPA and offscreen mode.
No claim that this demonstrates legal sufficiency or exact source correspondence.

## Before running the helper

Build a binary-compatible release stack from controlled QtBase, QtSvg,
PySide and Shiboken source plus any required dependencies. Obtain actual
upstream wheel build revisions, patches and configuration or build a new
frozen release from transparent controlled inputs. Record source locations,
hashes, build toolchain/SDK, commands, build flags, dependencies and actual
notices. The documented Qt for Python Windows build guide and Qt Windows
build guide are starting points, not the final recipe:
https://doc.qt.io/qtforpython-6.8/building_from_source/windows.html and
https://doc.qt.io/qt-6.8/windows-building.html.

Prepare a JSON BUILD_RECORD with these keys: source_revisions,
source_archive_hashes, patches, toolchain, configuration, commands.
Each value should document the actual candidate build; a reviewer must
check the record. Provide a rebuilt folder containing the exact relative
paths of all Qt libraries and bindings from WINDOWS_RUNTIME_INVENTORY.json,
including plugins. Use a dedicated Windows x64 VM. Do not modify the
original installation or distribute the replacement before review.

From a repository checkout and Python 3.11 on the Windows evaluation VM:

```powershell
python scripts/validate_qt_replacement.py --app C:\RC4\PyNetLab --rebuilt C:\RebuiltQt --inventory C:\RC4\WINDOWS_RUNTIME_INVENTORY.json --build-record C:\BuildRecord.json --output C:\ReplacementReport
```

The helper records original and replacement hashes, two smoke test outputs
and the build record. Perform additional interactive testing and verify
the loaded module paths reflect the rebuilt copies (e.g., with a trusted
module inspection tool). Retain screenshots/logs and evidence of all labs
loading, native UI, simulation, save/reopen, and restoration. If a modified
library is incompatible, diagnose and record failure instead of treating
an unchanged binary as evidence of modification. Review user-facing
replacement directions and source access separately.

Status: helper's path selection checked against the actual RC3 inventory;
synthetic staging and rejection tests passed. No independently rebuilt
Windows Qt library set has been supplied or tested, and precise wheel
source correspondence remains unverified.
