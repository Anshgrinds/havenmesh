"""
Unit tests for HavenMesh Offline Clinical & Survival Compendium.
"""

import unittest
from havenmesh.compendium import list_protocols, get_protocol, search_protocols


class TestHavenMeshCompendium(unittest.TestCase):
    def test_list_protocols(self):
        all_protocols = list_protocols()
        self.assertGreaterEqual(len(all_protocols), 8)

        # Filter by category
        medical = list_protocols(category="MEDICAL")
        self.assertGreater(len(medical), 0)
        for p in medical:
            self.assertEqual(p["category"], "MEDICAL")

        survival = list_protocols(category="SURVIVAL")
        self.assertGreater(len(survival), 0)
        for p in survival:
            self.assertEqual(p["category"], "SURVIVAL")

    def test_get_protocol(self):
        cpr = get_protocol("cpr-cardiac-arrest")
        self.assertIsNotNone(cpr)
        self.assertEqual(cpr["title"], "Adult & Pediatric CPR Protocol")
        self.assertIn("steps", cpr)
        self.assertIn("warnings", cpr)

        tourniquet = get_protocol("massive-hemorrhage-tourniquet")
        self.assertIsNotNone(tourniquet)
        self.assertIn("steps", tourniquet)

        none_proto = get_protocol("nonexistent-protocol-xyz")
        self.assertIsNone(none_proto)

    def test_search_protocols(self):
        # Search by symptom / keyword
        results = search_protocols("bleeding")
        self.assertGreater(len(results), 0)
        found_ids = [r["id"] for r in results]
        self.assertIn("massive-hemorrhage-tourniquet", found_ids)

        # Search for water purification
        water_results = search_protocols("purification")
        self.assertGreater(len(water_results), 0)
        self.assertIn("water-purification", [r["id"] for r in water_results])


if __name__ == "__main__":
    unittest.main()
