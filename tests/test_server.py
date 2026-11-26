"""
Integration tests for HavenMesh REST API and Static File Server.
Uses Python's standard library urllib with zero external dependencies.
"""

import json
import os
import socket
import tempfile
import threading
import time
import unittest
import urllib.request
import urllib.error
from pathlib import Path

from havenmesh.server import run_server


def find_ephemeral_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class TestHavenMeshServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.TemporaryDirectory()
        cls.db_path = os.path.join(cls.temp_dir.name, "server_test.db")
        cls.port = find_ephemeral_port()
        cls.server = run_server(host="127.0.0.1", port=cls.port, db_path=cls.db_path)
        cls.server_thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.server_thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        time.sleep(0.3)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.temp_dir.cleanup()

    def _get_json(self, path: str):
        url = f"{self.base_url}{path}"
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req) as resp:
            data = resp.read().decode("utf-8")
            return resp.status, json.loads(data)

    def _post_json(self, path: str, payload: dict):
        url = f"{self.base_url}{path}"
        data_bytes = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data_bytes,
            headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req) as resp:
            data = resp.read().decode("utf-8")
            return resp.status, json.loads(data)

    def _patch_json(self, path: str, payload: dict):
        url = f"{self.base_url}{path}"
        data_bytes = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data_bytes,
            headers={"Content-Type": "application/json"},
            method="PATCH"
        )
        with urllib.request.urlopen(req) as resp:
            data = resp.read().decode("utf-8")
            return resp.status, json.loads(data)

    def test_status_endpoint(self):
        status, data = self._get_json("/api/status")
        self.assertEqual(status, 200)
        self.assertIn("node_id", data)
        self.assertIn("total_sos", data)

    def test_config_endpoint(self):
        status, data = self._get_json("/api/config")
        self.assertEqual(status, 200)
        self.assertEqual(data["station_name"], "Primary Haven Outpost")

    def test_sos_crud_flow(self):
        payload = {
            "triage_level": "IMMEDIATE",
            "category": "MEDICAL",
            "reporter_name": "Nurse Kelly",
            "location": "North Entrance",
            "description": "Severe burns from gas explosion",
            "num_people": 3
        }
        status, res = self._post_json("/api/sos", payload)
        self.assertEqual(status, 201)
        sos_id = res["id"]
        self.assertEqual(res["triage_level"], "IMMEDIATE")

        # GET all
        status, list_data = self._get_json("/api/sos")
        self.assertEqual(status, 200)
        self.assertGreaterEqual(len(list_data), 1)

        # GET specific
        status, single_data = self._get_json(f"/api/sos/{sos_id}")
        self.assertEqual(status, 200)
        self.assertEqual(single_data["reporter_name"], "Nurse Kelly")

        # PATCH
        patch_payload = {
            "status": "IN_PROGRESS",
            "responder_notes": "Burn kit deployed"
        }
        status, patch_res = self._patch_json(f"/api/sos/{sos_id}", patch_payload)
        self.assertEqual(status, 200)
        self.assertEqual(patch_res["status"], "IN_PROGRESS")

    def test_persons_registry_flow(self):
        payload = {
            "full_name": "Michael Chang",
            "status": "SAFE",
            "age_group": "ADULT",
            "current_location": "Shelter Gym Sector 1"
        }
        status, res = self._post_json("/api/persons", payload)
        self.assertEqual(status, 201)
        person_id = res["id"]

        status, list_data = self._get_json("/api/persons")
        self.assertEqual(status, 200)
        self.assertGreaterEqual(len(list_data), 1)

    def test_resources_flow(self):
        payload = {
            "resource_type": "GENERATOR_POWER",
            "title": "Diesel Gen 50kW",
            "location": "Field Hospital Annex",
            "quantity_status": "ABUNDANT"
        }
        status, res = self._post_json("/api/resources", payload)
        self.assertEqual(status, 201)

        status, list_data = self._get_json("/api/resources")
        self.assertEqual(status, 200)
        self.assertGreaterEqual(len(list_data), 1)

    def test_bulletins_flow(self):
        payload = {
            "title": "Fresh Water Tanker Arrival",
            "message": "Water truck arriving at 15:00 at Station Gate.",
            "priority": "HIGH",
            "sender_name": "Logistics Dispatch"
        }
        status, res = self._post_json("/api/bulletins", payload)
        self.assertEqual(status, 201)

        status, list_data = self._get_json("/api/bulletins")
        self.assertEqual(status, 200)
        self.assertGreaterEqual(len(list_data), 1)

    def test_compendium_endpoints(self):
        status, protocols = self._get_json("/api/compendium")
        self.assertEqual(status, 200)
        self.assertIsInstance(protocols, list)
        self.assertGreater(len(protocols), 5)

        status, single = self._get_json("/api/compendium/cpr-cardiac-arrest")
        self.assertEqual(status, 200)
        self.assertEqual(single["id"], "cpr-cardiac-arrest")

    def test_sync_capsule_export_and_import(self):
        # Export
        status, capsule = self._get_json("/api/sync/export")
        self.assertEqual(status, 200)
        self.assertEqual(capsule["protocol"], "HAVENMESH_CAPSULE_V1")
        self.assertIn("signature_hash", capsule)

        # Import
        status, import_res = self._post_json("/api/sync/import", capsule)
        self.assertEqual(status, 200)
        self.assertTrue(import_res["success"])

    def test_qr_code_endpoint(self):
        status, qr_data = self._get_json("/api/qr/generate?text=http://127.0.0.1:8080")
        self.assertEqual(status, 200)
        self.assertIn("svg", qr_data)
        self.assertTrue(qr_data["svg"].startswith("<svg"))

    def test_static_files(self):
        # Index.html
        url = f"{self.base_url}/"
        with urllib.request.urlopen(url) as resp:
            self.assertEqual(resp.status, 200)
            content = resp.read().decode("utf-8")
            self.assertIn("HavenMesh", content)

        # Style.css
        url = f"{self.base_url}/style.css"
        with urllib.request.urlopen(url) as resp:
            self.assertEqual(resp.status, 200)
            content = resp.read().decode("utf-8")
            self.assertIn(":root", content)

        # App.js
        url = f"{self.base_url}/app.js"
        with urllib.request.urlopen(url) as resp:
            self.assertEqual(resp.status, 200)
            content = resp.read().decode("utf-8")
            self.assertIn("function", content)

        # Manifest.json
        url = f"{self.base_url}/manifest.json"
        with urllib.request.urlopen(url) as resp:
            self.assertEqual(resp.status, 200)


if __name__ == "__main__":
    unittest.main()
