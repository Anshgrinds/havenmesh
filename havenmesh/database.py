"""
HavenMesh Database Module.
Zero-dependency, resilient SQLite store with WAL mode and transaction safety.
"""

import sqlite3
import os
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional


def iso_now() -> str:
    """Current UTC timestamp in ISO 8601 format."""
    return datetime.now(timezone.utc).isoformat()


class Database:
    def __init__(self, db_path: str = "havenmesh.db"):
        self.db_path = db_path
        self._init_db()

    @contextmanager
    def get_connection(self):
        conn = sqlite3.connect(self.db_path, timeout=30.0)
        conn.row_factory = sqlite3.Row
        # Enable WAL mode for high concurrency in disaster mesh operations
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _init_db(self):
        with self.get_connection() as conn:
            # Node and station config
            conn.execute("""
                CREATE TABLE IF NOT EXISTS config (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
            """)

            # Emergency SOS & Triage requests
            conn.execute("""
                CREATE TABLE IF NOT EXISTS sos_requests (
                    id TEXT PRIMARY KEY,
                    triage_level TEXT NOT NULL,  -- IMMEDIATE (Red), DELAYED (Yellow), MINIMAL (Green), EXPECTANT (Black)
                    category TEXT NOT NULL,      -- MEDICAL, TRAPPED, WATER_FOOD, INFANT_ELDERLY, POWER_HEAT, HAZARD, OTHER
                    reporter_name TEXT NOT NULL,
                    contact_info TEXT,
                    location TEXT NOT NULL,
                    description TEXT NOT NULL,
                    num_people INTEGER DEFAULT 1,
                    status TEXT DEFAULT 'OPEN',  -- OPEN, IN_PROGRESS, RESOLVED, CANCELLED
                    responder_notes TEXT DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    node_id TEXT NOT NULL,
                    lamport_clock INTEGER DEFAULT 1
                );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_sos_triage ON sos_requests(triage_level, status);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_sos_updated ON sos_requests(updated_at);")

            # Missing Persons and Family Safe-Check Registry
            conn.execute("""
                CREATE TABLE IF NOT EXISTS persons (
                    id TEXT PRIMARY KEY,
                    full_name TEXT NOT NULL,
                    status TEXT NOT NULL,        -- SAFE, HOSPITALIZED, SEARCHING_FOR_FAMILY, MISSING
                    age_group TEXT DEFAULT 'ADULT', -- CHILD, TEEN, ADULT, ELDERLY
                    gender TEXT DEFAULT 'UNKNOWN',
                    last_seen_location TEXT,
                    current_location TEXT,
                    medical_needs TEXT,
                    family_contact TEXT,
                    notes TEXT,
                    reported_by TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    node_id TEXT NOT NULL,
                    lamport_clock INTEGER DEFAULT 1
                );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_persons_name ON persons(full_name);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_persons_status ON persons(status);")

            # Critical Supplies and Relief Resources
            conn.execute("""
                CREATE TABLE IF NOT EXISTS resources (
                    id TEXT PRIMARY KEY,
                    resource_type TEXT NOT NULL, -- POTABLE_WATER, FOOD_RATIONS, FIRST_AID, GENERATOR_POWER, SHELTER_BEDS, SANITATION, COMMUNICATIONS
                    title TEXT NOT NULL,
                    location TEXT NOT NULL,
                    quantity_status TEXT NOT NULL, -- ABUNDANT, MODERATE, CRITICAL_LOW, DEPLETED
                    operating_hours TEXT,
                    notes TEXT,
                    verified INTEGER DEFAULT 1,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    node_id TEXT NOT NULL,
                    lamport_clock INTEGER DEFAULT 1
                );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_resources_type ON resources(resource_type);")

            # Official Bulletins and Hazard Warnings
            conn.execute("""
                CREATE TABLE IF NOT EXISTS bulletins (
                    id TEXT PRIMARY KEY,
                    severity TEXT NOT NULL,      -- INFO, WARNING, DANGER
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    source TEXT NOT NULL,
                    pinned INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    node_id TEXT NOT NULL,
                    lamport_clock INTEGER DEFAULT 1
                );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_bulletins_pinned ON bulletins(pinned, created_at DESC);")

            # Mesh Sync history
            conn.execute("""
                CREATE TABLE IF NOT EXISTS sync_capsules (
                    id TEXT PRIMARY KEY,
                    origin_node_id TEXT NOT NULL,
                    records_count INTEGER NOT NULL,
                    capsule_hash TEXT NOT NULL,
                    imported_at TEXT NOT NULL
                );
            """)

            # Initialize Default Config if missing
            cur = conn.cursor()
            cur.execute("SELECT value FROM config WHERE key = 'node_id';")
            if not cur.fetchone():
                node_id = f"haven-{uuid.uuid4().hex[:8]}"
                cur.execute("INSERT INTO config (key, value) VALUES ('node_id', ?);", (node_id,))
                cur.execute("INSERT INTO config (key, value) VALUES ('station_name', 'Primary Haven Outpost');")
                cur.execute("INSERT INTO config (key, value) VALUES ('lamport_clock', '1');")
                cur.execute("INSERT INTO config (key, value) VALUES ('incident_name', 'Active Crisis Response');")

                # Insert initial Welcome Bulletin
                init_bulletin_id = str(uuid.uuid4())
                now = iso_now()
                cur.execute("""
                    INSERT INTO bulletins (id, severity, title, content, source, pinned, created_at, updated_at, node_id, lamport_clock)
                    VALUES (?, 'WARNING', 'HavenMesh Emergency Network Activated',
                    'Local emergency mesh hub is live. Cell service and public internet may be unavailable. Use this terminal to log urgent SOS calls, check in your family status, review survival guides, or locate clean drinking water and power stations.',
                    'Incident Commander', 1, ?, ?, ?, 1);
                """, (init_bulletin_id, now, now, node_id))

    def get_config(self, key: str, default: Optional[str] = None) -> Optional[str]:
        with self.get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT value FROM config WHERE key = ?;", (key,))
            row = cur.fetchone()
            return row["value"] if row else default

    def set_config(self, key: str, value: str):
        with self.get_connection() as conn:
            conn.execute("INSERT OR REPLACE INTO config (key, value) VALUES (?, ?);", (key, str(value)))

    def get_node_id(self) -> str:
        return self.get_config("node_id", "haven-unknown") or "haven-unknown"

    def advance_lamport_clock(self, incoming_clock: int = 0, remote_clock: int = 0) -> int:
        incoming = max(incoming_clock, remote_clock)
        with self.get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT value FROM config WHERE key = 'lamport_clock';")
            row = cur.fetchone()
            current_clock = int(row["value"]) if row else 1
            new_clock = max(current_clock, incoming) + 1
            cur.execute("INSERT OR REPLACE INTO config (key, value) VALUES ('lamport_clock', ?);", (str(new_clock),))
            return new_clock

    # --- SOS Requests ---
    def create_sos(self, data: Optional[Dict[str, Any]] = None, **kwargs) -> Dict[str, Any]:
        clock = self.advance_lamport_clock()
        payload = dict(data or {})
        payload.update(kwargs)
        req_id = payload.get("id") or str(uuid.uuid4())
        now = iso_now()
        node_id = self.get_node_id()
        num_people = int(payload.get("num_people", 1))

        with self.get_connection() as conn:
            conn.execute("""
                INSERT INTO sos_requests (
                    id, triage_level, category, reporter_name, contact_info,
                    location, description, num_people, status, responder_notes,
                    created_at, updated_at, node_id, lamport_clock
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                req_id,
                payload.get("triage_level", "DELAYED").upper(),
                payload.get("category", "OTHER").upper(),
                payload.get("reporter_name", "Anonymous Survivor"),
                payload.get("contact_info", ""),
                payload.get("location", "Unknown Location"),
                payload.get("description", ""),
                num_people,
                payload.get("status", "OPEN").upper(),
                payload.get("responder_notes", ""),
                now,
                now,
                node_id,
                clock
            ))
        return self.get_sos(req_id) or {}

    def get_sos(self, sos_id: str) -> Optional[Dict[str, Any]]:
        with self.get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM sos_requests WHERE id = ?;", (sos_id,))
            row = cur.fetchone()
            return dict(row) if row else None

    def update_sos(self, sos_id: str, updates: Optional[Dict[str, Any]] = None, **kwargs) -> Optional[Dict[str, Any]]:
        clock = self.advance_lamport_clock()
        now = iso_now()
        payload = dict(updates or {})
        payload.update(kwargs)
        allowed = {"triage_level", "category", "status", "responder_notes", "location", "num_people"}
        clauses = []
        params = []
        for k, v in payload.items():
            if k in allowed:
                clauses.append(f"{k} = ?")
                params.append(v)
        if not clauses:
            return self.get_sos(sos_id)
        clauses.extend(["updated_at = ?", "lamport_clock = ?"])
        params.extend([now, clock, sos_id])

        with self.get_connection() as conn:
            conn.execute(f"UPDATE sos_requests SET {', '.join(clauses)} WHERE id = ?;", params)
        return self.get_sos(sos_id)

    def list_sos(self, triage: Optional[str] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
        with self.get_connection() as conn:
            cur = conn.cursor()
            query = "SELECT * FROM sos_requests WHERE 1=1"
            params: List[Any] = []
            if triage:
                query += " AND triage_level = ?"
                params.append(triage.upper())
            if status:
                query += " AND status = ?"
                params.append(status.upper())
            query += """
                ORDER BY 
                    CASE triage_level 
                        WHEN 'IMMEDIATE' THEN 1 
                        WHEN 'DELAYED' THEN 2 
                        WHEN 'MINIMAL' THEN 3 
                        WHEN 'EXPECTANT' THEN 4 
                        ELSE 5 
                    END, 
                    updated_at DESC;
            """
            cur.execute(query, params)
            return [dict(r) for r in cur.fetchall()]

    # --- Persons Registry ---
    def register_person(self, data: Optional[Dict[str, Any]] = None, **kwargs) -> Dict[str, Any]:
        clock = self.advance_lamport_clock()
        payload = dict(data or {})
        payload.update(kwargs)
        person_id = payload.get("id") or str(uuid.uuid4())
        now = iso_now()
        node_id = self.get_node_id()

        with self.get_connection() as conn:
            conn.execute("""
                INSERT INTO persons (
                    id, full_name, status, age_group, gender,
                    last_seen_location, current_location, medical_needs,
                    family_contact, notes, reported_by,
                    created_at, updated_at, node_id, lamport_clock
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                person_id,
                payload.get("full_name", "Unknown Person").strip(),
                payload.get("status", "SAFE").upper(),
                payload.get("age_group", "ADULT").upper(),
                payload.get("gender", "UNKNOWN").upper(),
                payload.get("last_seen_location", ""),
                payload.get("current_location", ""),
                payload.get("medical_needs", ""),
                payload.get("family_contact", ""),
                payload.get("notes", ""),
                payload.get("reported_by", "Self"),
                now,
                now,
                node_id,
                clock
            ))
        return self.get_person(person_id) or {}

    def get_person(self, person_id: str) -> Optional[Dict[str, Any]]:
        with self.get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM persons WHERE id = ?;", (person_id,))
            row = cur.fetchone()
            return dict(row) if row else None

    def update_person(self, person_id: str, updates: Optional[Dict[str, Any]] = None, **kwargs) -> Optional[Dict[str, Any]]:
        clock = self.advance_lamport_clock()
        now = iso_now()
        payload = dict(updates or {})
        payload.update(kwargs)
        allowed = {"full_name", "status", "age_group", "current_location", "medical_needs", "family_contact", "notes"}
        clauses = []
        params = []
        for k, v in payload.items():
            if k in allowed:
                clauses.append(f"{k} = ?")
                params.append(v)
        if not clauses:
            return self.get_person(person_id)
        clauses.extend(["updated_at = ?", "lamport_clock = ?"])
        params.extend([now, clock, person_id])

        with self.get_connection() as conn:
            conn.execute(f"UPDATE persons SET {', '.join(clauses)} WHERE id = ?;", params)
        return self.get_person(person_id)

    def list_persons(self, query: Optional[str] = None, search: Optional[str] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
        term = query or search
        with self.get_connection() as conn:
            cur = conn.cursor()
            sql = "SELECT * FROM persons WHERE 1=1"
            params: List[Any] = []
            if status:
                sql += " AND status = ?"
                params.append(status.upper())
            if term:
                sql += " AND (full_name LIKE ? OR current_location LIKE ? OR last_seen_location LIKE ?)"
                pattern = f"%{term}%"
                params.extend([pattern, pattern, pattern])
            sql += " ORDER BY updated_at DESC;"
            cur.execute(sql, params)
            return [dict(r) for r in cur.fetchall()]

    # --- Resources ---
    def create_resource(self, data: Optional[Dict[str, Any]] = None, **kwargs) -> Dict[str, Any]:
        clock = self.advance_lamport_clock()
        payload = dict(data or {})
        payload.update(kwargs)
        res_id = payload.get("id") or str(uuid.uuid4())
        now = iso_now()
        node_id = self.get_node_id()

        with self.get_connection() as conn:
            conn.execute("""
                INSERT INTO resources (
                    id, resource_type, title, location, quantity_status,
                    operating_hours, notes, verified, created_at, updated_at,
                    node_id, lamport_clock
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                res_id,
                payload.get("resource_type", "POTABLE_WATER").upper(),
                payload.get("title", "Resource Hub"),
                payload.get("location", "Central Camp"),
                payload.get("quantity_status", "ABUNDANT").upper(),
                payload.get("operating_hours", "24/7"),
                payload.get("notes", ""),
                1 if payload.get("verified", True) else 0,
                now,
                now,
                node_id,
                clock
            ))
        return self.get_resource(res_id) or {}

    def get_resource(self, res_id: str) -> Optional[Dict[str, Any]]:
        with self.get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM resources WHERE id = ?;", (res_id,))
            row = cur.fetchone()
            return dict(row) if row else None

    def update_resource(self, res_id: str, updates: Optional[Dict[str, Any]] = None, **kwargs) -> Optional[Dict[str, Any]]:
        clock = self.advance_lamport_clock()
        now = iso_now()
        payload = dict(updates or {})
        payload.update(kwargs)
        allowed = {"quantity_status", "location", "operating_hours", "notes", "verified", "title"}
        clauses = []
        params = []
        for k, v in payload.items():
            if k in allowed:
                clauses.append(f"{k} = ?")
                params.append(v)
        if not clauses:
            return self.get_resource(res_id)
        clauses.extend(["updated_at = ?", "lamport_clock = ?"])
        params.extend([now, clock, res_id])

        with self.get_connection() as conn:
            conn.execute(f"UPDATE resources SET {', '.join(clauses)} WHERE id = ?;", params)
        return self.get_resource(res_id)

    def list_resources(self, resource_type: Optional[str] = None) -> List[Dict[str, Any]]:
        with self.get_connection() as conn:
            cur = conn.cursor()
            query = "SELECT * FROM resources WHERE 1=1"
            params: List[Any] = []
            if resource_type:
                query += " AND resource_type = ?"
                params.append(resource_type.upper())
            query += " ORDER BY updated_at DESC;"
            cur.execute(query, params)
            return [dict(r) for r in cur.fetchall()]

    # --- Bulletins ---
    def create_bulletin(self, data: Optional[Dict[str, Any]] = None, **kwargs) -> Dict[str, Any]:
        clock = self.advance_lamport_clock()
        payload = dict(data or {})
        payload.update(kwargs)
        b_id = payload.get("id") or str(uuid.uuid4())
        now = iso_now()
        node_id = self.get_node_id()

        severity = payload.get("severity") or payload.get("priority", "INFO")
        content = payload.get("content") or payload.get("message", "")
        source = payload.get("source") or payload.get("sender_name", "Outpost Staff")

        with self.get_connection() as conn:
            conn.execute("""
                INSERT INTO bulletins (
                    id, severity, title, content, source, pinned,
                    created_at, updated_at, node_id, lamport_clock
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                b_id,
                severity.upper(),
                payload.get("title", "Notice"),
                content,
                source,
                1 if payload.get("pinned") else 0,
                now,
                now,
                node_id,
                clock
            ))
        return self.get_bulletin(b_id) or {}

    def get_bulletin(self, b_id: str) -> Optional[Dict[str, Any]]:
        with self.get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM bulletins WHERE id = ?;", (b_id,))
            row = cur.fetchone()
            return dict(row) if row else None

    def list_bulletins(self) -> List[Dict[str, Any]]:
        with self.get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM bulletins ORDER BY pinned DESC, created_at DESC;")
            return [dict(r) for r in cur.fetchall()]

    # --- Disaster Dashboard Stats ---
    def get_stats(self) -> Dict[str, Any]:
        with self.get_connection() as conn:
            cur = conn.cursor()

            cur.execute("SELECT COUNT(*) AS total FROM sos_requests;")
            total_sos = cur.fetchone()["total"]

            cur.execute("SELECT COUNT(*) AS total FROM sos_requests WHERE status != 'RESOLVED' AND status != 'CANCELLED';")
            active_sos = cur.fetchone()["total"]

            cur.execute("SELECT COUNT(*) AS total FROM sos_requests WHERE status = 'OPEN';")
            open_sos = cur.fetchone()["total"]

            cur.execute("SELECT COUNT(*) AS total FROM sos_requests WHERE triage_level = 'IMMEDIATE' AND status != 'RESOLVED';")
            immediate_sos = cur.fetchone()["total"]

            cur.execute("SELECT COUNT(*) AS total FROM persons;")
            total_persons = cur.fetchone()["total"]

            cur.execute("SELECT COUNT(*) AS total FROM persons WHERE status = 'SAFE';")
            safe_persons = cur.fetchone()["total"]

            cur.execute("SELECT COUNT(*) AS total FROM persons WHERE status = 'MISSING';")
            missing_persons = cur.fetchone()["total"]

            cur.execute("SELECT COUNT(*) AS total FROM resources WHERE quantity_status != 'DEPLETED';")
            active_resources = cur.fetchone()["total"]

            return {
                "node_id": self.get_node_id(),
                "station_name": self.get_config("station_name", "Primary Haven Outpost"),
                "incident_name": self.get_config("incident_name", "Active Crisis"),
                "total_sos": total_sos,
                "open_sos": open_sos,
                "active_sos_count": active_sos,
                "immediate_sos": immediate_sos,
                "immediate_triage_count": immediate_sos,
                "total_persons": total_persons,
                "persons_safe_count": safe_persons,
                "persons_missing_count": missing_persons,
                "active_resources_count": active_resources,
                "server_time": iso_now(),
            }
