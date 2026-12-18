# 🚨 HavenMesh

> **Autonomous, Zero-Dependency Offline Emergency Communications, Triage Dispatch, and Survivor Registry Hub.**  
> *When the power grid fails, cell towers go dark, and the internet disappears — HavenMesh keeps communities connected, triaged, and alive.*

[![CI](https://github.com/Anshgrinds/havenmesh/actions/workflows/ci.yml/badge.svg)](https://github.com/Anshgrinds/havenmesh/actions)
[![License: MIT](https://img.shields.io/badge/License-MIT-red.svg)](LICENSE)
[![Python: 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-0%20external-brightgreen.svg)](pyproject.toml)
[![Offline First](https://img.shields.io/badge/network-100%25%20offline-orange.svg)](havenmesh/web)

![HavenMesh Offline Crisis Triage and Emergency Hub Dashboard](docs/preview.png)

---

## 🌍 The Global Crisis Problem

When major natural disasters (earthquakes, tsunamis, category 5 hurricanes, severe floods, wildfires) or infrastructure blackouts occur:

1. **Telecom Collapse within Hours:** Cellular base stations run out of backup battery power within 2 to 6 hours. Fiber backhauls sever. Centralized cloud platforms (WhatsApp, emergency SMS, social media, government portals) go completely dead.
2. **First Responders Are Blind:** Incident commanders and community volunteers have zero visibility into who is trapped under debris, where catastrophic arterial bleeds are occurring, or where infants and the elderly lack water.
3. **App Stores Are Unreachable:** You cannot ask desperate survivors in a crisis zone to *"download our app from Google Play or the App Store"* when there is **zero internet access**.
4. **Aid Logistics Disconnect:** Relief convoys deliver redundant supplies to already-stocked shelters while improvised medical stations 2 kilometers away run out of potable water, clean dressings, and generator fuel.

---

## ⚡ The HavenMesh Solution

**HavenMesh** turns **any laptop, Raspberry Pi, old desktop, or field terminal** into a self-contained, zero-install emergency response outpost.

```
                   ┌──────────────────────────────────────────────┐
                   │        HAVENMESH DISASTER NODE HOST          │
                   │  (Laptop / Raspberry Pi / Off-Grid Solar PC) │
                   │       Zero Dependencies • Pure Python        │
                   └──────────────────────┬───────────────────────┘
                                          │
                 ┌────────────────────────┴────────────────────────┐
                 ▼                                                 ▼
     [ Local Wi-Fi Hotspot ]                            [ USB / Sneakernet Mesh ]
   Survivors & First Responders                       Inter-Station Capsule Sync
                 │                                                 │
       ┌─────────┴─────────┐                             ┌─────────┴─────────┐
       ▼                   ▼                             ▼                   ▼
  📱 Any Phone       💻 Any Tablet                  💾 USB Flash       📻 LoRa / Radio
 (No App Install)   (Offline PWA Hub)             (Lamport Capsule)    (Capsule JSON)
```

- **Zero External Dependencies:** Built 100% on Python's standard library (`sqlite3`, `http.server`, `socket`, `hashlib`). Requires **no `pip install`**, no Node.js, and no container runtimes.
- **Zero App Installation for Survivors:** Any survivor connects to the outpost's local Wi-Fi hotspot or ad-hoc network and points their phone's camera at the terminal's ASCII/SVG QR code. The full tactical PWA interface opens instantly in their default mobile browser.
- **START Triage Dispatch:** Implements the international Simple Triage and Rapid Treatment standard:
  - 🔴 **IMMEDIATE (Red):** Life-threatening trauma (airway, catastrophic hemorrhage, tension pneumothorax).
  - 🟡 **DELAYED (Yellow):** Serious injuries requiring care but not in immediate shock.
  - 🟢 **MINIMAL (Green):** Walking wounded capable of self-care or helping others.
  - ⚫ **EXPECTANT (Black):** Deceased or injuries incompatible with survival under field constraints.
- **Survivor & Missing Persons Safe-Check:** Real-time searchable registry allowing families to check in as "SAFE", tag medical vulnerabilities (e.g. insulin/dialysis needs), and locate separated relatives.
- **Relief Supply & Shelter Logistics:** Live status tracking for clean drinking water points, emergency generators, hot rations, sanitation stations, and shelter bed vacancies.
- **Embedded Clinical & Survival Compendium:** Authoritative offline step-by-step guides for:
  - Adult & Pediatric CPR (includes an **interactive 110 BPM audio-visual metronome**)
  - Tourniquet application for massive hemorrhage
  - Choking & airway clearance (Heimlich maneuver)
  - Emergency drinking water purification (rolling boil, household bleach chlorination, SODIS solar disinfection)
  - Thermal & chemical burn management
  - Extremity fracture immobilization & splinting
  - Hypothermia & heat stroke stabilization
  - Crush injury & compartment syndrome management
  - Field emergency sanitation & waste control
- **Store-and-Forward Mesh Synchronization:** Isolated nodes across ravines, flooded valleys, or collapsed districts exchange SHA-256 cryptographically verified **Capsules** via USB drives, SD cards, or radio packets. Conflict resolution uses **Lamport Logical Clocks** and Last-Write-Wins (LWW) CRDT mechanics.

---

## 🚀 Quickstart (Running an Emergency Node)

### 1. Launch with One Command

HavenMesh requires only Python 3.9+ installed on your machine:

```bash
# Clone the repository
git clone https://github.com/Anshgrinds/havenmesh.git
cd havenmesh

# Launch the node (automatically detects network IPs and displays QR code)
python -m havenmesh
```

Or run the direct desktop launcher:
```bash
python app.py
```

On Windows, double-click **`HavenMesh.bat`** (or `HavenMesh.vbs` for silent background execution).

### 2. Connect Mobile Devices

When HavenMesh launches, it prints a scannable QR code directly in the terminal:

```
  ██╗  ██╗ █████╗ ██╗   ██╗███████╗███╗   ██╗███╗   ███╗███████╗███████╗██╗  ██╗
  ██║  ██║██╔══██╗██║   ██║██╔════╝████╗  ██║████╗ ████║██╔════╝██╔════╝██║  ██║
  ███████║███████║██║   ██║█████╗  ██╔██╗ ██║██╔████╔██║█████╗  ███████╗███████║
  ██╔══██║██╔══██║╚██╗ ██╔╝██╔══╝  ██║╚██╗██║██║╚██╔╝██║██╔══╝  ╚════██║██╔══██║
  ██║  ██║██║  ██║ ╚████╔╝ ███████╗██║ ╚████║██║ ╚═╝ ██║███████╗███████║██║  ██║
  ╚═╝  ╚═╝╚═╝  ╚═╝  ╚═══╝  ╚══════╝╚═╝  ╚═══╝╚═╝     ╚═╝╚══════╝╚══════╝╚═╝  ╚═╝

  🚨 HAVENMESH ACTIVE — OFFLINE CRISIS RESPONSE NODE
  ▶ Local Machine Access:  http://localhost:8080
  ▶ Wi-Fi / Hotspot Access: http://192.168.1.105:8080
```

1. Enable your laptop's **Mobile Hotspot** (or connect everyone to the same portable battery-powered travel router).
2. Any survivor or medic connects to the Wi-Fi and scans the QR code.
3. The responsive disaster dashboard opens with zero internet access.

---

## 📡 Store-and-Forward Mesh Architecture

In large disasters, outposts across different relief zones cannot maintain a continuous Wi-Fi link. HavenMesh bridges this with **Store-and-Forward Mesh Sync**:

```
 [ Field Outpost Alpha ]                                [ Main Hospital Outpost ]
   ├─ SOS Requests                                         ├─ SOS Requests
   ├─ Survivor Registry                                    ├─ Survivor Registry
   └─ Supplies List                                        └─ Supplies List
          │                                                       ▲
          ▼                                                       │
  [ Export Capsule ]                                     [ Import Capsule ]
          │                                                       ▲
          └──────► [ Volunteer Courier / USB Drive / LoRa ] ──────┘
```

1. **Export Capsule:** Click **"Export Sync Capsule"** on Outpost Alpha (or `GET /api/sync/export`). It packages all new triage calls, survivor registries, and resource statuses into a compact, SHA-256 signed JSON capsule.
2. **Sneakernet Transport:** A rescue boat, volunteer cyclist, or drone carries the USB stick to Outpost Beta.
3. **Import & Reconcile:** Click **"Import Capsule"** on Outpost Beta. HavenMesh verifies cryptographic integrity and merges records seamlessly using **Lamport Logical Clock** ordering.

---

## 🛠️ REST API Specification

HavenMesh includes a clean, lightweight REST API for programmatic automation and headless field nodes:

| Method | Endpoint | Description |
|:---|:---|:---|
| `GET` | `/api/status` | Current outpost status, node ID, and live triage statistics |
| `GET` | `/api/config` | Outpost name, incident title, and Lamport clock value |
| `POST` | `/api/config` | Update station name or active incident identifier |
| `GET` | `/api/sos` | List active emergency requests (supports `?triage=IMMEDIATE&status=OPEN`) |
| `POST` | `/api/sos` | Create an emergency SOS request |
| `PATCH`| `/api/sos/<id>` | Update SOS triage status (`IN_PROGRESS`, `RESOLVED`, responder notes) |
| `GET` | `/api/persons` | Search survivor registry (supports `?search=Name`) |
| `POST` | `/api/persons` | Register a survivor or missing person report |
| `PATCH`| `/api/persons/<id>` | Update person status (`SAFE`, `HOSPITALIZED`, `MISSING`) |
| `GET` | `/api/resources` | List supplies & shelters (supports `?type=POTABLE_WATER`) |
| `POST` | `/api/resources` | Register a new relief supply point |
| `PATCH`| `/api/resources/<id>` | Update supply status (`ABUNDANT`, `CRITICAL_LOW`, `DEPLETED`) |
| `GET` | `/api/bulletins` | List official announcements and hazard alerts |
| `POST` | `/api/bulletins` | Broadcast an emergency alert bulletin |
| `GET` | `/api/compendium` | List emergency medical & survival clinical protocols |
| `GET` | `/api/compendium/<id>` | Get detailed step-by-step instructions for a specific protocol |
| `GET` | `/api/sync/export` | Export a signed cryptographic capsule of outpost records |
| `POST` | `/api/sync/import` | Ingest and reconcile an external outpost sync capsule |
| `GET` | `/api/qr` | Dynamic SVG or JSON QR code generator for field access URLs |

---

## 🧪 Automated Test Suite

HavenMesh includes a complete unit and integration test suite with zero external test dependencies:

```bash
# Run all tests via standard library unittest
python -m unittest discover -s tests -v
```

All 24 test cases validate database transaction isolation, WAL concurrency, capsule SHA-256 signing, Lamport clock ordering, REST endpoints, and static file delivery.

---

## 📄 License

This project is licensed under the [MIT License](LICENSE) - free for humanitarian agencies, emergency responders, communities, and individuals worldwide.
