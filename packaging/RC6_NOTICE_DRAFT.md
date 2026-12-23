# Review-only draft: proposed RC6 third-party notice structure

**NOT APPROVED FOR INSTALLER USE OR PUBLIC DISTRIBUTION.**
No RC6 installer exists; source download locations and final terms must be
verified and approved before this draft may be converted into a
recipient-facing notice. Retain the original application MIT LICENSE and
all applicable unmodified upstream notices. This is a proposed presentation
and checklist, not a replacement for license texts.

## Proposed visible notice (setup and installed documentation)

PyNetLab is an MIT-licensed application. Its Windows package includes
third-party software subject to separate terms. These terms apply to the
respective third-party components, not a blanket relicensing of PyNetLab.

- Qt 6.8.3, PySide6 and Shiboken6: identify the reviewed LGPL/GPL terms, full
  license texts and any other applicable terms; provide corresponding source,
  build/replacement/refreeze instructions, and the approved version-specific
  recipient source location. Include the rights required under the reviewed
  terms, without restricting permitted modification or debugging.
- CPython 3.11.9 and incorporated components: retain the original Python
  license and reviewed additional exact version-specific notices, including
  relevant external library and generated data terms.
- PyInstaller 6.16.0: retain the exact reviewed license/exception and
  applicable helper/bootloader and third-party notices.
- Inno Setup 6.7.1: retain its exact license and reviewed installer and
  uninstaller engine component notices.
- This installation program uses RemObjects Pascal Script, available at
  https://github.com/remobjects/pascalscript. Include the exact pinned
  license and approved visible attribution.
- Microsoft Visual C++ v14 x64 runtime: obtained separately from Microsoft;
  not included in the controlled evaluation payload.

The final third-party notice index must identify exact version and installed
paths, map each applicable component to its unmodified license and notice text,
identify approved corresponding source/reconstruction instructions, and
specify a verified durable download location for any required materials.
All placeholders or pending decisions must be resolved before RC6 creation.

## Checklist before converting to actual notice

- Verify all original 30 review records and all applicable records in the
  190-member expanded Qt notice collection (including the 22 recoveries).
- Review the E3D supplement manifest and selected exact source/license
  anchors; do not turn source-file evidence or build-only dependencies
  into claims of distribution.
- Add verified historical Unicode data terms and any other newly identified
  applicable texts; no assumption that a generic license covers them.
- Make prominent reviewed notice accessible during setup and after install
  (including the documented location of full terms).
- Do not link an expiring Actions artifact as final recipient source delivery.
- Record qualified review and exact final text hashes, deliver the reviewed
  materials, then proceed to a new candidate workflow. No release approval
  is implied.
