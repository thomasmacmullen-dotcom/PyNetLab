"""Partition/reference checks for Stage E3A."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from audit_rc5_final_notices import references, read_notice_rows

class NoticeReviewTests(unittest.TestCase):
    def test_multiple_license_and_copyright_refs(self):
        n="qtbase.tar.xz/qtbase/src/component/qt_attribution.json"
        r=references(n,{"LicenseFile":"A.txt","LicenseFiles":["B","../C"],"CopyrightFile":"COPYRIGHT"})
        self.assertEqual([v["archive_member"] for v in r],[
            "qtbase.tar.xz/qtbase/src/component/A.txt","qtbase.tar.xz/qtbase/src/component/B",
            "qtbase.tar.xz/qtbase/src/C","qtbase.tar.xz/qtbase/src/component/COPYRIGHT"])
    def test_no_source_escape(self):
        with self.assertRaises(ValueError):
            references("base.tar.xz/base/src/qt_attribution.json",{"LicenseFile":"../../../outside"})
    def test_descriptor_and_actual_log(self):
        n="base.tar.xz/base/src/qt_attribution.json"
        r=read_notice_rows({n:b'{"Id":"zlib","LicenseFile":"LICENSE"}'},
            {"qtbase-build.log":["Linking C static library lib/Qt6BundledZLIB.lib"]})
        self.assertEqual(len(r),1)
        self.assertEqual(r[0]["final_inclusion"],"REVIEW REQUIRED")
        self.assertIn("Qt6BundledZLIB.lib",r[0]["build_log_evidence"])
if __name__=="__main__":unittest.main()
