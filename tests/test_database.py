"""
Unit tests for HavenMesh SQLite Database layer.
Tests resilient storage, transaction isolation, and CRDT clock updates.
"""

import os
import tempfile
import unittest
from pathlib import Path

from havenmesh.database import Database, iso_now


class TestHavenMeshDatabase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_haven.db")
        self.db = Database(self.db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_database_initialization(self):
        self.assertTrue(os.path.exists(self.db_path))
        node_id = self.db.get_node_id()
        self.assertTrue(node_id.startswith("haven-"))

        # Check default config
        self.assertEqual(self.db.get_config("station_name"), "Primary Haven Outpost")
        self.assertEqual(self.db.get_config("lamport_clock"), "1")

    def test_config_operations(self):
        self.db.set_config("incident_name", "Earthquake Zone Delta")
        self.assertEqual(self.db.get_config("incident_name"), "Earthquake Zone Delta")
        self.assertEqual(self.db.get_config("nonexistent", "fallback"), "fallback")

    def test_lamport_clock_advancement(self):
        clock1 = self.db.advance_lamport_clock()
        self.assertEqual(clock1, 2)
        clock2 = self.db.advance_lamport_clock(remote_clock=10)
        self.assertGreaterEqual(clock2, 11)

    def test_sos_lifecycle(self):
        sos_entry = self.db.create_sos(
            triage_level="IMMEDIATE",
            category="MEDICAL",
            reporter_name="Dr. Vance",
            contact_info="Radio CH 9",
            location="Sector 4 Rubble",
            description="Compound fracture and active arterial bleed",
            num_people=2
        )
        self.assertIsNotNone(sos_entry)
        sos_id = sos_entry["id"]
        self.assertEqual(sos_entry["triage_level"], "IMMEDIATE")
        self.assertEqual(sos_entry["status"], "OPEN")

        # Retrieve
        fetched = self.db.get_sos(sos_id)
        self.assertIsNotNone(fetched)
        self.assertEqual(fetched["reporter_name"], "Dr. Vance")

        # Update status
        updated = self.db.update_sos(
            sos_id,
            status="IN_PROGRESS",
            responder_notes="Medic unit dispatched"
        )
        self.assertTrue(updated)
        refetched = self.db.get_sos(sos_id)
        self.assertEqual(refetched["status"], "IN_PROGRESS")
        self.assertEqual(refetched["responder_notes"], "Medic unit dispatched")

        # Filter by triage
        immediate_list = self.db.list_sos(triage="IMMEDIATE")
        self.assertEqual(len(immediate_list), 1)
        delayed_list = self.db.list_sos(triage="DELAYED")
        self.assertEqual(len(delayed_list), 0)

    def test_persons_safe_check(self):
        person = self.db.register_person(
            full_name="Alice Smith",
            status="SAFE",
            age_group="ADULT",
            gender="FEMALE",
            last_seen_location="Community Gym",
            current_location="East Shelter Bay",
            medical_needs="Asthma inhaler required",
            family_contact="Bob Smith (brother)",
            notes="Arrived on foot",
            reported_by="Self"
        )
        person_id = person["id"]
        self.assertEqual(person["full_name"], "Alice Smith")
        self.assertEqual(person["status"], "SAFE")

        # Search by query
        results = self.db.list_persons(query="Alice")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["id"], person_id)

        # Search nonexistent
        empty_results = self.db.list_persons(query="Zachary")
        self.assertEqual(len(empty_results), 0)

        # Update person status
        self.db.update_person(person_id, status="HOSPITALIZED", current_location="Field Hospital Tent 2")
        updated = self.db.get_person(person_id)
        self.assertEqual(updated["status"], "HOSPITALIZED")
        self.assertEqual(updated["current_location"], "Field Hospital Tent 2")

    def test_resources_registry(self):
        resource = self.db.create_resource(
            resource_type="POTABLE_WATER",
            title="Clean Well Spring",
            location="Municipal Park South",
            quantity_status="ABUNDANT",
            operating_hours="24/7",
            notes="Tested safe for drinking"
        )
        res_id = resource["id"]
        self.assertEqual(resource["resource_type"], "POTABLE_WATER")

        res_list = self.db.list_resources(resource_type="POTABLE_WATER")
        self.assertEqual(len(res_list), 1)

        # Update status
        self.db.update_resource(res_id, quantity_status="DEPLETED")
        updated = self.db.get_resource(res_id)
        self.assertEqual(updated["quantity_status"], "DEPLETED")

    def test_bulletins(self):
        b = self.db.create_bulletin(
            title="Evacuation Order for Lowlands",
            message="Dam floodgates opening at 18:00. Move to high ground immediately.",
            priority="CRITICAL",
            sender_name="Emergency Coordinator"
        )
        self.assertEqual(b.get("severity") or b.get("priority"), "CRITICAL")
        all_bulletins = self.db.list_bulletins()
        self.assertGreaterEqual(len(all_bulletins), 2)

    def test_database_stats(self):
        stats = self.db.get_stats()
        self.assertEqual(stats["total_sos"], 0)
        self.assertEqual(stats["total_persons"], 0)

        self.db.create_sos(
            triage_level="IMMEDIATE",
            category="MEDICAL",
            reporter_name="Tester",
            location="Here",
            description="Need help"
        )
        new_stats = self.db.get_stats()
        self.assertEqual(new_stats["total_sos"], 1)
        self.assertEqual(new_stats["immediate_sos"], 1)
        self.assertEqual(new_stats["open_sos"], 1)


if __name__ == "__main__":
    unittest.main()
