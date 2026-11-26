"""
HavenMesh Offline Survival & Medical Compendium.
Embedded authoritative field protocols for off-grid crisis response.
"""

from typing import List, Dict, Any, Optional

SURVIVAL_PROTOCOLS: List[Dict[str, Any]] = [
    {
        "id": "cpr-cardiac-arrest",
        "category": "MEDICAL",
        "title": "Adult & Pediatric CPR Protocol",
        "summary": "Life-saving chest compressions and ventilation for unresponsive victims with absent or abnormal breathing.",
        "urgency": "CRITICAL_IMMEDIATE",
        "interactive_tool": "cpr_metronome",  # Signals UI to offer CPR audio/visual metronome (110 BPM)
        "steps": [
            "Verify scene safety. Check responsiveness by tapping shoulders and shouting 'Are you OK?'.",
            "Check breathing and carotid pulse for no more than 10 seconds. Gasps (agonal breathing) count as NO breathing.",
            "Call for help immediately. Assign a specific bystander to fetch an AED or medical kit.",
            "Position victim flat on firm ground. Kneel beside their chest.",
            "Place heel of one hand on center of chest (lower half of sternum), interlock other hand on top.",
            "Deliver compressions hard and fast: 100-120 compressions per minute, 2 to 2.4 inches (5-6 cm) deep.",
            "Allow FULL chest recoil between each compression. Do not lean on the chest.",
            "If trained in rescue breaths, give 30 compressions followed by 2 breaths (head-tilt, chin-lift, seal mouth, 1 second per breath). If untrained, perform continuous Hands-Only CPR.",
            "Switch compressors every 2 minutes (approx. 5 cycles) to prevent exhaustion."
        ],
        "warnings": [
            "Never stop compressions for more than 10 seconds.",
            "For infants under 1 year: use 2 fingers on center of chest, compress 1.5 inches deep."
        ]
    },
    {
        "id": "massive-hemorrhage-tourniquet",
        "category": "MEDICAL",
        "title": "Severe Hemorrhage & Arterial Tourniquet",
        "summary": "Control catastrophic external bleeding from limb trauma or debris puncture wounds.",
        "urgency": "CRITICAL_IMMEDIATE",
        "steps": [
            "Expose wound: cut or tear away clothing to see source of bleeding.",
            "Apply direct, aggressive pressure using sterile gauze, clean cloth, or bare hands directly onto bleeding vessel.",
            "If bleeding from an arm or leg does not stop, apply an arterial tourniquet (CAT, SOF-T, or improvised):",
            "Place tourniquet 2 to 3 inches above wound (never over a joint; if unsure, place 'High and Tight' on limb).",
            "Pull strap tight, eliminate all slack before twisting windlass.",
            "Twist windlass rod until bright red pulsing bleeding STOPS and distal pulse disappears.",
            "Lock windlass securely in clip/buckle.",
            "Write exact application time (e.g. 'T 14:30') on victim's forehead or on tourniquet time strap.",
            "If bleeding continues, apply a second tourniquet proximal to (above) the first."
        ],
        "warnings": [
            "NEVER loosen or remove a tourniquet once applied in the field—only qualified surgical teams may remove it.",
            "Do NOT use thin wire, string, or zip ties as improvised tourniquets—they lacerate skin and nerve bundles. Use wide webbing, belt, or cloth band (>1.5 inches wide)."
        ]
    },
    {
        "id": "airway-choking",
        "category": "MEDICAL",
        "title": "Airway Obstruction & Choking Rescue",
        "summary": "Clearing foreign body airway obstructions in conscious and unconscious victims.",
        "urgency": "CRITICAL_IMMEDIATE",
        "steps": [
            "Recognize severe obstruction: victim clutching throat, unable to speak, cough, or breathe; turning cyanotic (blue).",
            "Stand behind victim. Wrap arms around waist. Lean victim slightly forward.",
            "Make a fist with one hand, thumb side inward, positioned just above navel (well below rib cage xiphoid process).",
            "Grasp fist with your other hand. Deliver quick, forceful upward and inward thrusts (Heimlich maneuver).",
            "Repeat until object is expelled or victim becomes unconscious.",
            "If victim loses consciousness: lower safely to the floor. Call for medical help and immediately begin CPR.",
            "Each time airway is opened during CPR, look in mouth; if object is clearly visible, sweep it out with finger. NEVER blind sweep."
        ],
        "warnings": [
            "For pregnant women or obese individuals: deliver thrusts over center of breastbone (chest thrusts), not abdomen.",
            "For infants: alternate 5 firm back slaps between shoulder blades (infant face down on forearm) and 5 chest thrusts (infant face up)."
        ]
    },
    {
        "id": "water-purification",
        "category": "SURVIVAL",
        "title": "Emergency Drinking Water Disinfection",
        "summary": "Methods to eliminate biological pathogens (bacteria, viruses, Giardia, Cryptosporidium) from raw water sources.",
        "urgency": "HIGH",
        "steps": [
            "Pre-filtration: Pour cloudy/turbid water through clean cloth, coffee filter, or let silt settle for 1-2 hours.",
            "Method 1 (Boiling - Gold Standard): Bring water to a vigorous rolling boil for at least 1 full minute (3 minutes at elevations > 2,000 meters / 6,500 feet). Allow to cool naturally.",
            "Method 2 (Household Bleach Chlorination): Use plain, unscented household liquid chlorine bleach (5-6% sodium hypochlorite):",
            "- Clear water: Add 2 drops per 1 liter (or 8 drops / 1/8 teaspoon per 1 gallon).",
            "- Cloudy water: Add 4 drops per 1 liter (or 16 drops / 1/4 teaspoon per 1 gallon).",
            "- Stir thoroughly and let stand for 30 MINUTES before drinking. Water should have a faint chlorine odor.",
            "Method 3 (SODIS Solar Disinfection): Fill clear plastic PET bottles with clear water. Expose horizontally to direct tropical sunlight on metal roof/foil for 6 hours (or 2 days if overcast)."
        ],
        "warnings": [
            "NEVER use scented, color-safe, or splash-less bleach (they contain toxic detergents).",
            "Boiling and chlorine kill microbes, but do NOT remove toxic chemicals, heavy metals, or petroleum contaminants. Avoid water near industrial chemical spills."
        ]
    },
    {
        "id": "burns-treatment",
        "category": "MEDICAL",
        "title": "Thermal Burns & Chemical Exposure",
        "summary": "Stabilizing partial and full-thickness burns, preventing shock and infection.",
        "urgency": "HIGH",
        "steps": [
            "Extinguish fire, remove victim from heat/smoke hazard.",
            "Cool the burn IMMEDIATELY with clean, cool running water for 10-20 minutes.",
            "Gently remove rings, watches, belts, or tight clothing near the burned area before swelling starts.",
            "Do NOT remove clothing that has melted and stuck to burned skin—cut around it.",
            "Cover burned area loosely with a dry, clean, sterile non-adherent dressing or clean plastic wrap.",
            "Elevate burned limbs if possible to reduce edema swelling.",
            "Keep victim warm with blankets around unburned areas to prevent hypothermia."
        ],
        "warnings": [
            "NEVER apply ice, ice water, butter, oil, toothpaste, or ointments to deep burns—ice causes tissue necrosis.",
            "Never pop burn blisters—intact skin is the body's only barrier against fatal sepsis."
        ]
    },
    {
        "id": "hypothermia-heatstroke",
        "category": "MEDICAL",
        "title": "Hypothermia & Heat Stroke Extremes",
        "summary": "Stabilizing core body temperature in cold exposure or heat collapse.",
        "urgency": "HIGH",
        "steps": [
            "HYPOTHERMIA (Shivering stops, slurred speech, confusion, drowsiness):",
            "- Shelter from wind and rain. Remove wet clothing immediately.",
            "- Insulate from cold ground using foam pads, sleeping bags, dry leaves, or cardboard.",
            "- Rewarm core first: wrap in thermal blankets (Burrito wrap). Apply warm (not scalding) bottles wrapped in cloth to armpits, groin, and neck.",
            "- Give warm, sweetened non-caffeinated liquids only if fully conscious and swallowing.",
            "HEAT STROKE (Core temp >40°C / 104°F, altered mental state, delirium, hot dry or profusely sweating skin):",
            "- Move to shade immediately. Remove excess clothing.",
            "- Aggressive rapid cooling: immerse in cool water, or spray/sponge with water and vigorously fan air across body.",
            "- Apply ice packs or cool cloths to neck, armpits, and groin."
        ],
        "warnings": [
            "Heat stroke is a medical emergency with 50% mortality if untreated—cooling must start immediately.",
            "Do NOT vigorously rub frostbitten or hypothermic limbs—this causes tissue shearing and can trigger cardiac arrest."
        ]
    },
    {
        "id": "fractures-splinting",
        "category": "MEDICAL",
        "title": "Fractures & Spinal Precautions",
        "summary": "Immobilizing suspected bone fractures and handling potential spinal trauma.",
        "urgency": "MEDIUM",
        "steps": [
            "Suspect spinal trauma if high-impact fall (>3x victim height), motor vehicle crash, or collapsed building.",
            "Spinal precaution: Keep victim's head and neck in neutral alignment. Do NOT move victim unless in immediate lethal danger (fire/collapse).",
            "Check distal circulation, sensory, and motor function (pulse, finger/toe wiggle) before and after splinting.",
            "Immobilize the joint ABOVE and the joint BELOW the fracture site.",
            "Improvise rigid splints: straight tree branches, rolled magazines, cardboard, padded boards.",
            "Secure splints with cloth ties, bandages, or tape. Tie firmly but do NOT compromise blood flow.",
            "If bone has pierced skin (compound open fracture): cover wound with clean moist dressing. Do NOT push bone back in."
        ],
        "warnings": [
            "If toes or fingers become cold, pale, or numb after splinting, immediately loosen the splint bindings."
        ]
    },
    {
        "id": "disaster-earthquake",
        "category": "DISASTER_ACTION",
        "title": "Earthquake Response Protocols",
        "summary": "Immediate self-preservation during tremors and post-earthquake evacuation safety.",
        "urgency": "HIGH",
        "steps": [
            "DURING SHAKING: DROP to hands and knees. COVER head and neck under a sturdy table or desk. HOLD ON until shaking stops.",
            "If no shelter is nearby, drop against an interior wall and cover head/neck with arms and pillow/book.",
            "Stay AWAY from windows, exterior walls, chimneys, hanging light fixtures, and tall furniture.",
            "DO NOT run outside during shaking—falling masonry, glass, and electrical wires kill more people than building collapse.",
            "AFTER SHAKING: Check yourself and neighbors for injuries. Put on sturdy shoes to protect against glass.",
            "Check for gas leaks (smell of rotten eggs/sulfur). If detected, shut off main gas valve and leave building immediately. NEVER use matches, candles, or lighters.",
            "Be prepared for powerful aftershocks within minutes, hours, or days."
        ],
        "warnings": [
            "Never use elevators after an earthquake.",
            "Do NOT stand in doorways—modern door frames are not reinforced and can swing or collapse."
        ]
    },
    {
        "id": "signals-and-beacons",
        "category": "SIGNALS",
        "title": "Visual & Acoustic Distress Signals",
        "summary": "Universal ground-to-air visual markers, whistle patterns, and audio signals for search & rescue.",
        "urgency": "MEDIUM",
        "steps": [
            "Acoustic Signal: The international distress signal is THREE loud blasts of a whistle, horn, or shout. Pause 1 minute, repeat.",
            "Rescue teams reply with TWO blasts. Never signal unless genuine emergency.",
            "Visual Morse SOS: 3 short flashes, 3 long flashes, 3 short flashes (... --- ...). Use flashlight, mirror, or phone screen strobe.",
            "Ground-to-Air Markers: Lay rocks, contrasting clothing, or logs in 3-meter high letters:",
            "- 'V' : Require Assistance.",
            "- 'X' : Require Medical Assistance.",
            "- 'N' : Negative / No.",
            "- 'Y' : Affirmative / Yes.",
            "- '->' : Direction of Travel.",
            "Mirror Flash: Sight through a small hole or V-notch with fingers, flash sunlight at search helicopter or distant ridgeline."
        ],
        "warnings": [
            "Never aim high-powered green lasers directly at cockpit windscreens—it causes flash-blindness for pilots."
        ]
    }
]


def list_protocols(category: Optional[str] = None) -> List[Dict[str, Any]]:
    if not category:
        return SURVIVAL_PROTOCOLS
    cat = category.upper()
    return [p for p in SURVIVAL_PROTOCOLS if p["category"].upper() == cat]


def get_protocol(proto_id: str) -> Optional[Dict[str, Any]]:
    for p in SURVIVAL_PROTOCOLS:
        if p["id"] == proto_id:
            return p
    return None


def search_protocols(query: str) -> List[Dict[str, Any]]:
    q = query.lower()
    results = []
    for p in SURVIVAL_PROTOCOLS:
        if (q in p.get("id", "").lower() or 
            q in p.get("title", "").lower() or 
            q in p.get("summary", "").lower() or 
            any(q in s.lower() for s in p.get("steps", [])) or
            any(q in w.lower() for w in p.get("warnings", []))):
            results.append(p)
    return results
