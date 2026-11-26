"""
Unit tests for HavenMesh Store-and-Forward Mesh Synchronization.
Validates capsule packaging, cryptographic signature integrity, and reconciliation logic.
"""

import os
import tempfile
import unittest

from havenmesh.database import Database
from havenmesh.sync import generate_capsule, import_capsule, _compute_capsule_hash


class TestHavenMeshSync(unittest.TestCase):
    def setUp(self):
        self.temp_dir1 = tempfile.TemporaryDirectory()
        self.temp_dir2 = tempfile.TemporaryDirectory()
        self.db1 = Database(os.path.join(self.temp_dir1.name, "node1.db"))
        self.db2 = Database(os.path.join(self.temp_dir2.name, "node2.db"))

    def tearDown(self):
        self.temp_dir1.cleanup()
        self.temp_dir2.cleanup()

    def test_capsule_generation_and_integrity(self):
        # Seed node 1 with emergency data
        self.db1.create_sos(
            triage_level="IMMEDIATE",
            category="TRAPPED",
            reporter_name="Sam",
            location="Basement level",
            description="Trapped under collapsed beam"
        )
        self.db1.register_person(
            full_name="Sarah Connor",
            status="SAFE",
            current_location="Station Alpha"
        )

        capsule = generate_capsule(self.db1)

        self.assertEqual(capsule["protocol"], "HAVENMESH_CAPSULE_V1")
        self.assertEqual(capsule["record_counts"]["sos"], 1)
        self.assertEqual(capsule["record_counts"]["persons"], 1)
        self.assertTrue("signature_hash" in capsule)

        # Verify computed signature matches
        computed = _compute_capsule_hash(
            capsule["origin_node_id"],
            capsule["generated_at"],
            capsule["records"]
        )
        self.assertEqual(capsule["signature_hash"], computed)

    def test_capsule_tampering_rejection(self):
        self.db1.create_sos(
            triage_level="DELAYED",
            category="WATER_FOOD",
            reporter_name="Bob",
            location="Sector 2",
            description="Out of drinking water"
        )
        capsule = generate_capsule(self.db1)

        # Tamper with the records
        capsule["records"]["sos_requests"][0]["description"] = "TAMPERED PAYLOAD"

        success, msg, counts = import_capsule(self.db2, capsule)
        self.assertFalse(success)
        self.assertIn("mismatch", msg.lower())

    def test_capsule_reconciliation_between_nodes(self):
        # Create SOS on Node 1
        sos1 = self.db1.create_sos(
            triage_level="IMMEDIATE",
            category="MEDICAL",
            reporter_name="Paramedic Alex",
            location="Zone B Bridge",
            description="Bleeding controlled, needs transport"
        )
        sos_id = sos1["id"]

        # Node 2 starts completely empty
        self.assertEqual(len(self.db2.list_sos()), 0)

        # Generate capsule from Node 1 and import to Node 2
        cap1 = generate_capsule(self.db1)
        success, msg, counts = import_capsule(self.db2, cap1)

        self.assertTrue(success)
        self.assertEqual(counts["sos_added"], 1)

        # Verify Node 2 now has the record
        node2_sos = self.db2.get_sos(sos_id)
        self.assertIsNotNone(node2_sos)
        self.assertEqual(node2_sos["location"], "Zone B Bridge")
        self.assertEqual(node2_sos["status"], "OPEN")

        # Now update status on Node 2
        self.db2.update_sos(sos_id, status="RESOLVED", responder_notes="Evacuated via boat")

        # Node 2 exports capsule and syncs back to Node 1
        cap2 = generate_capsule(self.db2)
        success, msg, counts = import_capsule(self.db1, cap2)
        self.assertTrue(success)
        self.assertEqual(counts["sos_updated"], 1)

        # Node 1 should now reflect the updated RESOLVED status
        node1_sos = self.db1.get_sos(sos_id)
        self.assertEqual(node1_sos["status"], "RESOLVED")
        self.assertEqual(node1_sos["responder_notes"], "Evacuated via boat")


if __name__ == "__main__":
    unittest.main()
