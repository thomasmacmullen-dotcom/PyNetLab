# RC5 controlled evaluation: sources, notices, and replacement review

**Maintainer evaluation only. Public binary distribution HOLD.**

The original PyNetLab application source is the pinned v1.0 RC4 baseline
commit eec60b5df6b9e32b2a8880d6cccc90302dec9437 (MIT). The separate RC5
build recipe is identified by CONTROLLED_BUILD_INFO.json. PyNetLab's MIT
license does not replace the licenses of its third-party components.

## Evaluation source companion

The Stage D2 run supplies an evaluation companion containing the exact three
Qt/PySide/Shiboken source archives named in SOURCE_CANDIDATES.json, the
verified upstream notice-candidate ZIP, build commands, flags, toolchain
records, pinned build wheel identities, scripts/spec/installer recipe and
input hashes. Verify companion-manifest.json and the archive hashes before
using them. The independent build makes no changes to the upstream Qt source
archives and uses no stock Qt binding wheels or test-only markers. The
controlled package assembly and freeze are documented in the recipe.

The companion is temporary Actions evidence, **not a durable public source
delivery method**, nor an assertion that these three archives alone satisfy
all source requirements. The final public release needs a reviewed,
version-specific source and notice delivery plan that remains available and
includes all applicable build scripts, modifications, generated/configuration
inputs and other required source/materials.

## Practical replacement evaluation

On a test machine, install the evaluation candidate and keep a backup of
the full application folder. Close PyNetLab before examining or replacing
its external Qt libraries. The manifest and controlled-native-map.json
identify all 17 external Qt/PySide/Shiboken native paths beneath
PyNetLab/_internal. For a compatible independent rebuild using the source
companion and matching toolchain/ABI, preserve those paths when placing the
replacement DLL/PYD set in an isolated copy of the application. Do not
modify production or student files. Re-run the native and offscreen smoke
tests and compare loaded-module paths and hashes.

The separate Stage A/B experiments passed replacement of the frozen RC4
externals. They are not a proof of replacement/relinking of this exact RC5
candidate or of compliance. RC5's embedded Python binding support is now
built from the controlled CMake package and screened against source; assess
whether additional packaging/relinking material or instructions are required.
The final candidate needs its own recipient replacement demonstration.

## Notice review status

dependency-notices contains the actual freezing-environment notice candidates,
the version-matched upstream Qt notice-candidate archive, separate GPLv3 and
LGPLv3 texts, Python license candidate and Inno Setup 6.7.1 notice candidate.
The Qt third-party candidate archive is deliberately conservative. No
conclusion that every notice is applicable, or all applicable notices have
been included, has been made.

Review the actual Qt configuration and linked inputs, including Qt's bundled
zlib, PCRE2, libpng, JPEG, FreeType, HarfBuzz, DoubleConversion, Unicode/data
and other static/generated inputs. Configuration presence alone does not
establish inclusion in the final executable. Retain and review the 65
attribution descriptor candidates in the RC4 Qt notice triage. Review
PySide/Shiboken support source copyright; CPython 3.11.9 and applicable
zlib 1.3.1, bzip2 1.0.8, libmpdec 2.5.1, XZ/liblzma, Unicode and Windows
terms; PyInstaller 6.16.0 bootloader, runtime hooks and Apache-2.0 helper
headers; Inno Setup installer-engine conditions; and Microsoft's runtime
and compiler rights. All final dispositions require version-specific review.

RC5 does not package or download the MSVC redistributable and requires the
system x64 v14 runtime at least as new as the recorded actual compiler
version. Microsoft supplies the runtime separately. Do not bypass security
or institutional prerequisites.

References:
- https://www.qt.io/development/open-source-lgpl-obligations
- https://docs.python.org/3.11/license.html
- https://pyinstaller.org/en/v6.16.0/license.html
- https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist
- https://github.com/thomasmacmullen-dotcom/PyNetLab

This evaluation package and test report are not legal approval. Obtain
qualified licensing review of the exact candidate before public release.
