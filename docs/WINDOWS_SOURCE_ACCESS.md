# Windows source access plan (RC3, evaluation only)

The frozen source-candidate evidence ZIP was obtained from GitHub Actions
artifact 17484233161 (run 50910710719) and separately retained privately by
the maintainer on 2026-12-21. All three archived source SHA-256 hashes match
the build's source report, and the ZIP CRC checks passed.

Archive: PyNetLab_RC3_Verified_Upstream_Source_Candidates.zip
SHA-256: c4d8a8aa0cd82fe0beb2dcd58f00679be3d87bbf66d9732375ee692000142e90
Size: 67,703,128 bytes.

It includes source archives, wheel lock/metadata, source report and upstream
notice candidates. It is NOT a confirmed corresponding-source package and
the private archive is NOT public LGPL source access.

## Version-pinned upstream candidates

- [qtbase-everywhere-src-6.8.3.tar.xz](https://download.qt.io/archive/qt/6.8/6.8.3/submodules/qtbase-everywhere-src-6.8.3.tar.xz)
  - SHA-256: `56001b905601bb9023d399f3ba780d7fa940f3e4861e496a7c490331f49e0b80`
  - Bytes: 48426536; notice candidates: 130
- [qtsvg-everywhere-src-6.8.3.tar.xz](https://download.qt.io/archive/qt/6.8/6.8.3/submodules/qtsvg-everywhere-src-6.8.3.tar.xz)
  - SHA-256: `35eb516460f00f264eb504baa253432384351cf23fb9980a5857190e8deef438`
  - Bytes: 2009072; notice candidates: 10
- [pyside-setup-everywhere-src-6.8.3.tar.xz](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.8.3-src/pyside-setup-everywhere-src-6.8.3.tar.xz)
  - SHA-256: `d2c896f7f1a6a7ea4c9f98cfe317272fd139703ddf612b86999f09e48aeef0e6`
  - Bytes: 16611768; notice candidates: 28

The notice candidates are a collection for screening, not a determination
that all applicable attributions are complete. Review the specific shipped
binary modules and their included third-party code.

## Durable public location proposal

Use assets attached to a dedicated versioned GitHub Release in the repository
controlled by the PyNetLab maintainer, along with the binary when approved.
Publish the complete verified corresponding-source archive(s), build scripts,
configuration, patches, license texts, notice mapping and user replacement
instructions at no additional charge. Link them directly from the release
description and installed third-party notice. Include SHA-256 checksums.
Do not rely solely on upstream URLs, expiring CI artifacts, or the private
archive. Do not label current source candidates "corresponding source".

Before binary publication, complete the source correspondence review and
verify access and hashes in a signed-out session. Preserve the exact archives
and all historical source assets while the associated binary is offered
and as required by applicable licenses. Maintain an offline backup and
periodically validate access. Do not reuse or silently replace a versioned
archive; publish a distinct corrective artifact when needed. The maintainer
must authorize the final location and review the applicable license route.

## Reproduce verification

From the repository root, with the private evidence ZIP available locally:

```sh
python scripts/verify_rc3_source_archive.py PATH/TO/PyNetLab_RC3_Verified_Upstream_Source_Candidates.zip
```

This tests the archived candidate bytes, not legal sufficiency or source
correspondence.
