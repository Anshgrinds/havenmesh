"""
HavenMesh Store-and-Forward Mesh Synchronization.
Cryptographic capsule generation and conflict-free reconciliation across isolated nodes.
"""

import json
import hashlib
import uuid
from typing import Dict, Any, Tuple
from datetime import datetime, timezone
from havenmesh.database import Database, iso_now


def _compute_capsule_hash(origin_node_id: str, generated_at: str, records: Dict[str, Any]) -> str:
    canonical = json.dumps({
        "origin_node_id": origin_node_id,
        "generated_at": generated_at,
        "records": records
    }, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def generate_capsule(db: Database) -> Dict[str, Any]:
    """Generates an exportable mesh sync capsule of all current records."""
    node_id = db.get_node_id()
    station_name = db.get_config("station_name", "Haven Outpost") or "Haven Outpost"
    clock = db.advance_lamport_clock()
    now = iso_now()
    capsule_id = f"cap-{uuid.uuid4().hex[:12]}"

    records = {
        "sos_requests": db.list_sos(),
        "persons": db.list_persons(),
        "resources": db.list_resources(),
        "bulletins": db.list_bulletins()
    }

    sig_hash = _compute_capsule_hash(node_id, now, records)

    return {
        "protocol": "HAVENMESH_CAPSULE_V1",
        "capsule_id": capsule_id,
        "origin_node_id": node_id,
        "origin_station_name": station_name,
        "generated_at": now,
        "lamport_clock": clock,
        "record_counts": {
            "sos": len(records["sos_requests"]),
            "persons": len(records["persons"]),
            "resources": len(records["resources"]),
            "bulletins": len(records["bulletins"])
        },
        "records": records,
        "signature_hash": sig_hash
    }


def import_capsule(db: Database, capsule: Dict[str, Any]) -> Tuple[bool, str, Dict[str, int]]:
    """
    Imports and reconciles a mesh sync capsule.
    Uses Last-Write-Wins with Lamport Clocks and timestamp tie-breaking.
    """
    if not isinstance(capsule, dict):
        return False, "Invalid capsule format: expected JSON object", {}

    protocol = capsule.get("protocol")
    if protocol != "HAVENMESH_CAPSULE_V1":
        return False, f"Unsupported protocol: {protocol}", {}

    capsule_id = capsule.get("capsule_id")
    origin_node_id = capsule.get("origin_node_id")
    generated_at = capsule.get("generated_at")
    incoming_clock = int(capsule.get("lamport_clock", 1))
    records = capsule.get("records")
    sig_hash = capsule.get("signature_hash")

    if not all([capsule_id, origin_node_id, generated_at, isinstance(records, dict), sig_hash]):
        return False, "Missing required capsule headers or payload", {}

    # Verify SHA-256 integrity
    computed_hash = _compute_capsule_hash(origin_node_id, generated_at, records)
    if computed_hash != sig_hash:
        return False, f"Capsule integrity hash mismatch (expected {sig_hash[:8]}, computed {computed_hash[:8]})", {}

    # Check if already imported
    with db.get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM sync_capsules WHERE id = ?;", (capsule_id,))
        if cur.fetchone():
            return True, f"Capsule {capsule_id} already previously imported (idempotent skip)", {
                "sos_added": 0, "sos_updated": 0,
                "persons_added": 0, "persons_updated": 0,
                "resources_added": 0, "resources_updated": 0,
                "bulletins_added": 0, "bulletins_updated": 0
            }

    # Advance local Lamport clock
    db.advance_lamport_clock(incoming_clock)

    stats = {
        "sos_added": 0, "sos_updated": 0,
        "persons_added": 0, "persons_updated": 0,
        "resources_added": 0, "resources_updated": 0,
        "bulletins_added": 0, "bulletins_updated": 0
    }

    with db.get_connection() as conn:
        # Reconcile SOS requests
        for item in records.get("sos_requests", []):
            item_id = item.get("id")
            if not item_id:
                continue
            cur = conn.cursor()
            cur.execute("SELECT lamport_clock, updated_at FROM sos_requests WHERE id = ?;", (item_id,))
            local_row = cur.fetchone()
            item_clock = int(item.get("lamport_clock", 1))
            item_updated = item.get("updated_at", "")

            if not local_row:
                conn.execute("""
                    INSERT INTO sos_requests (
                        id, triage_level, category, reporter_name, contact_info,
                        location, description, num_people, status, responder_notes,
                        created_at, updated_at, node_id, lamport_clock
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """, (
                    item_id, item.get("triage_level", "DELAYED"), item.get("category", "OTHER"),
                    item.get("reporter_name", "Anonymous"), item.get("contact_info", ""),
                    item.get("location", "Unknown"), item.get("description", ""),
                    int(item.get("num_people", 1)), item.get("status", "OPEN"),
                    item.get("responder_notes", ""), item.get("created_at", iso_now()),
                    item_updated or iso_now(), item.get("node_id", origin_node_id), item_clock
                ))
                stats["sos_added"] += 1
            else:
                local_clock = int(local_row["lamport_clock"])
                local_updated = local_row["updated_at"]
                if item_clock > local_clock or (item_clock == local_clock and item_updated > local_updated):
                    conn.execute("""
                        UPDATE sos_requests SET
                            triage_level = ?, category = ?, reporter_name = ?,
                            contact_info = ?, location = ?, description = ?,
                            num_people = ?, status = ?, responder_notes = ?,
                            updated_at = ?, lamport_clock = ?
                        WHERE id = ?;
                    """, (
                        item.get("triage_level", "DELAYED"), item.get("category", "OTHER"),
                        item.get("reporter_name", "Anonymous"), item.get("contact_info", ""),
                        item.get("location", "Unknown"), item.get("description", ""),
                        int(item.get("num_people", 1)), item.get("status", "OPEN"),
                        item.get("responder_notes", ""), item_updated, item_clock, item_id
                    ))
                    stats["sos_updated"] += 1

        # Reconcile Persons
        for item in records.get("persons", []):
            item_id = item.get("id")
            if not item_id:
                continue
            cur = conn.cursor()
            cur.execute("SELECT lamport_clock, updated_at FROM persons WHERE id = ?;", (item_id,))
            local_row = cur.fetchone()
            item_clock = int(item.get("lamport_clock", 1))
            item_updated = item.get("updated_at", "")

            if not local_row:
                conn.execute("""
                    INSERT INTO persons (
                        id, full_name, status, age_group, gender,
                        last_seen_location, current_location, medical_needs,
                        family_contact, notes, reported_by,
                        created_at, updated_at, node_id, lamport_clock
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """, (
                    item_id, item.get("full_name", "Unknown"), item.get("status", "SAFE"),
                    item.get("age_group", "ADULT"), item.get("gender", "UNKNOWN"),
                    item.get("last_seen_location", ""), item.get("current_location", ""),
                    item.get("medical_needs", ""), item.get("family_contact", ""),
                    item.get("notes", ""), item.get("reported_by", "Peer Node"),
                    item.get("created_at", iso_now()), item_updated or iso_now(),
                    item.get("node_id", origin_node_id), item_clock
                ))
                stats["persons_added"] += 1
            else:
                local_clock = int(local_row["lamport_clock"])
                local_updated = local_row["updated_at"]
                if item_clock > local_clock or (item_clock == local_clock and item_updated > local_updated):
                    conn.execute("""
                        UPDATE persons SET
                            full_name = ?, status = ?, age_group = ?, gender = ?,
                            last_seen_location = ?, current_location = ?,
                            medical_needs = ?, family_contact = ?, notes = ?,
                            updated_at = ?, lamport_clock = ?
                        WHERE id = ?;
                    """, (
                        item.get("full_name", "Unknown"), item.get("status", "SAFE"),
                        item.get("age_group", "ADULT"), item.get("gender", "UNKNOWN"),
                        item.get("last_seen_location", ""), item.get("current_location", ""),
                        item.get("medical_needs", ""), item.get("family_contact", ""),
                        item.get("notes", ""), item_updated, item_clock, item_id
                    ))
                    stats["persons_updated"] += 1

        # Reconcile Resources
        for item in records.get("resources", []):
            item_id = item.get("id")
            if not item_id:
                continue
            cur = conn.cursor()
            cur.execute("SELECT lamport_clock, updated_at FROM resources WHERE id = ?;", (item_id,))
            local_row = cur.fetchone()
            item_clock = int(item.get("lamport_clock", 1))
            item_updated = item.get("updated_at", "")

            if not local_row:
                conn.execute("""
                    INSERT INTO resources (
                        id, resource_type, title, location, quantity_status,
                        operating_hours, notes, verified, created_at, updated_at,
                        node_id, lamport_clock
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """, (
                    item_id, item.get("resource_type", "POTABLE_WATER"), item.get("title", "Supply"),
                    item.get("location", ""), item.get("quantity_status", "ABUNDANT"),
                    item.get("operating_hours", "24/7"), item.get("notes", ""),
                    1 if item.get("verified", True) else 0,
                    item.get("created_at", iso_now()), item_updated or iso_now(),
                    item.get("node_id", origin_node_id), item_clock
                ))
                stats["resources_added"] += 1
            else:
                local_clock = int(local_row["lamport_clock"])
                local_updated = local_row["updated_at"]
                if item_clock > local_clock or (item_clock == local_clock and item_updated > local_updated):
                    conn.execute("""
                        UPDATE resources SET
                            resource_type = ?, title = ?, location = ?,
                            quantity_status = ?, operating_hours = ?, notes = ?,
                            verified = ?, updated_at = ?, lamport_clock = ?
                        WHERE id = ?;
                    """, (
                        item.get("resource_type", "POTABLE_WATER"), item.get("title", "Supply"),
                        item.get("location", ""), item.get("quantity_status", "ABUNDANT"),
                        item.get("operating_hours", "24/7"), item.get("notes", ""),
                        1 if item.get("verified", True) else 0,
                        item_updated, item_clock, item_id
                    ))
                    stats["resources_updated"] += 1

        # Reconcile Bulletins
        for item in records.get("bulletins", []):
            item_id = item.get("id")
            if not item_id:
                continue
            cur = conn.cursor()
            cur.execute("SELECT id FROM bulletins WHERE id = ?;", (item_id,))
            if not cur.fetchone():
                conn.execute("""
                    INSERT INTO bulletins (
                        id, severity, title, content, source, pinned,
                        created_at, updated_at, node_id, lamport_clock
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """, (
                    item_id, item.get("severity", "INFO"), item.get("title", "Notice"),
                    item.get("content", ""), item.get("source", "Peer Node"),
                    1 if item.get("pinned") else 0,
                    item.get("created_at", iso_now()), item.get("updated_at", iso_now()),
                    item.get("node_id", origin_node_id), int(item.get("lamport_clock", 1))
                ))
                stats["bulletins_added"] += 1

        # Record capsule in history
        total_records = (stats["sos_added"] + stats["sos_updated"] +
                         stats["persons_added"] + stats["persons_updated"] +
                         stats["resources_added"] + stats["resources_updated"] +
                         stats["bulletins_added"])
        conn.execute("""
            INSERT INTO sync_capsules (id, origin_node_id, records_count, capsule_hash, imported_at)
            VALUES (?, ?, ?, ?, ?);
        """, (capsule_id, origin_node_id, total_records, sig_hash, iso_now()))

    return True, f"Successfully merged capsule from node {origin_node_id}", stats
