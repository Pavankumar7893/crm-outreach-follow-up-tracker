import tempfile, unittest
from pathlib import Path
from tracker import add_contact, due_followups, export_contacts, init_db, list_contacts, log_inbound_call, update_contact

class TrackerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "test.db"
        init_db(self.db)
    def tearDown(self):
        self.temp.cleanup()

    def test_add_and_list(self):
        cid = add_contact(self.db, full_name=" Avery  Morgan ", company="Northstar Studio", email="AVERY@example.test", phone="+1 (202) 555-0101")
        row = list_contacts(self.db)[0]
        self.assertEqual(cid, 1)
        self.assertEqual(row["full_name"], "Avery Morgan")
        self.assertEqual(row["email"], "avery@example.test")
        self.assertEqual(row["phone"], "+12025550101")

    def test_duplicate_email_rejected(self):
        add_contact(self.db, full_name="Avery Morgan", company="Northstar", email="a@example.test")
        with self.assertRaises(Exception):
            add_contact(self.db, full_name="Second Person", company="Second Co", email="A@example.test")

    def test_due_and_status_update(self):
        cid = add_contact(self.db, full_name="Jordan Lee", company="Blue Oak", email="jordan@example.test", next_follow_up="2026-12-08")
        self.assertEqual(len(due_followups(self.db, "2026-12-08")), 1)
        update_contact(self.db, cid, status="paused")
        self.assertEqual(len(due_followups(self.db, "2026-12-20")), 0)

    def test_call_log_and_export(self):
        log_inbound_call(self.db, caller_name="Caller A", category="Billing", summary="Asked for billing support", routed_to="Billing Team")
        add_contact(self.db, full_name="Casey Patel", company="Harbor Labs", phone="2025550103")
        target = Path(self.temp.name) / "contacts.csv"
        self.assertEqual(export_contacts(self.db, target), 1)
        self.assertIn("Casey Patel", target.read_text(encoding="utf-8"))

if __name__ == "__main__":
    unittest.main()
