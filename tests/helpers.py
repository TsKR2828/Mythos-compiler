from __future__ import annotations

from typing import Any

from mythos.ids import stable_id


def valid_ritual(unit_id: str, *, entry_id: str | None = None) -> dict[str, Any]:
    return {
        "entry_id": entry_id or stable_id("ent", "valid ritual fixture"),
        "entry_type": "ritual",
        "title": "Traceable offering",
        "culture_area": "east_asia_sinitic",
        "temporal": {"claims": []},
        "geo": {
            "culture_area": "east_asia_sinitic",
            "secondary_areas": [],
            "region_note": "",
            "lat": None,
            "lon": None,
        },
        "summary": "A fixture whose claims remain tied to its source unit.",
        "evidence": [{"unit_ref": unit_id, "support_type": "direct"}],
        "relations": [],
        "annotation_layers": {"human": {}, "machine": {}},
        "purpose": ["offering"],
        "target": ["deities"],
        "medium": ["smoke"],
        "offerings": ["incense"],
        "officiant": "ritual specialist",
        "timing_rule": "as recorded",
        "procedure": [
            {"step": 1, "action": "Offer incense.", "evidence_ref": f"{unit_id}#c0-5"}
        ],
    }


def valid_narrative(unit_id: str) -> dict[str, Any]:
    return {
        "entry_id": stable_id("ent", "valid narrative fixture"),
        "entry_type": "narrative",
        "title": "A traceable story",
        "culture_area": "germanic_norse",
        "temporal": {"claims": []},
        "geo": {
            "culture_area": "germanic_norse",
            "secondary_areas": [],
            "region_note": "",
            "lat": None,
            "lon": None,
        },
        "summary": "",
        "evidence": [{"unit_ref": unit_id, "support_type": "direct"}],
        "relations": [],
        "annotation_layers": {"human": {}, "machine": {}},
        "characters": [],
        "propp_sequence": None,
        "atu_types": [],
        "motifs": [],
    }

