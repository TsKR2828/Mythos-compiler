"""Human/machine annotation persistence without cross-layer overwrites (§3.3, §7.1)."""

from __future__ import annotations

import re
from copy import deepcopy
from typing import Any, Sequence

from mythos.errors import MorphologyError
from mythos.morphology.propp import ProppValidation, validate_propp_sequence
from mythos.storage.database import Database


_MOTIF = re.compile(r"^[A-Z][0-9]+(?:\.[0-9]+)*$")
_HUMAN_ATU = re.compile(r"^(?:ATU )?([0-9]+[A-Z]?)$")


def _unique(values: Sequence[str], label: str) -> list[str]:
    result = list(values)
    if len(set(result)) != len(result):
        raise MorphologyError(f"duplicate {label} annotations are forbidden")
    return result


class AnnotationStore:
    """Store human annotations and machine outputs in permanently separate objects."""

    def __init__(self, database: Database) -> None:
        self.database = database

    def _entry(self, entry_id: str) -> dict[str, Any]:
        entry = self.database.get_entry(entry_id)
        if entry is None:
            raise MorphologyError(f"entry not found: {entry_id}")
        return entry

    @staticmethod
    def _layers(entry: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
        layers = entry.get("annotation_layers")
        if not isinstance(layers, dict):
            raise MorphologyError("entry annotation_layers is not an object")
        human = layers.get("human")
        machine = layers.get("machine")
        if not isinstance(human, dict) or not isinstance(machine, dict):
            raise MorphologyError("entry annotation_layers must contain human and machine objects")
        return human, machine

    @staticmethod
    def _require_narrative(entry: dict[str, Any], kind: str) -> None:
        if entry.get("entry_type") != "narrative":
            raise MorphologyError(f"{kind} requires a narrative entry")

    def annotate_propp(self, entry_id: str, values: Sequence[str]) -> ProppValidation:
        validation = validate_propp_sequence(values)
        entry = self._entry(entry_id)
        self._require_narrative(entry, "Propp")
        human, _ = self._layers(entry)
        stored = list(validation.sequence)
        entry["propp_sequence"] = stored
        human["propp_sequence"] = stored
        self.database.update_entry(entry)
        return validation

    def annotate_motifs(self, entry_id: str, values: Sequence[str]) -> list[str]:
        motifs = _unique([value.strip() for value in values], "motif")
        invalid = [value for value in motifs if _MOTIF.fullmatch(value) is None]
        if invalid:
            raise MorphologyError(f"invalid motif codes: {invalid!r}")
        entry = self._entry(entry_id)
        human, _ = self._layers(entry)
        human["motifs"] = motifs
        if entry.get("entry_type") == "narrative":
            entry["motifs"] = motifs
        self.database.update_entry(entry)
        return motifs

    def annotate_atu_types(self, entry_id: str, values: Sequence[str]) -> list[str]:
        normalized: list[str] = []
        for raw_value in values:
            value = raw_value.strip()
            match = _HUMAN_ATU.fullmatch(value)
            if match is None:
                raise MorphologyError(
                    f"invalid human ATU type {raw_value!r}; expected digits with optional letter suffix"
                )
            normalized.append(f"ATU {match.group(1)}")
        atu_types = _unique(normalized, "ATU")
        entry = self._entry(entry_id)
        self._require_narrative(entry, "ATU")
        human, _ = self._layers(entry)
        entry["atu_types"] = atu_types
        human["atu_types"] = atu_types
        self.database.update_entry(entry)
        return atu_types

    def set_machine_atu_result(self, entry_id: str, result: dict[str, Any]) -> None:
        entry = self._entry(entry_id)
        self._require_narrative(entry, "ATU classifier")
        _, machine = self._layers(entry)
        machine["atu_classifier"] = deepcopy(result)
        self.database.update_entry(entry)

    def annotations(self, entry_id: str, *, include_machine: bool = False) -> dict[str, Any]:
        entry = self._entry(entry_id)
        human_layer, machine_layer = self._layers(entry)
        human = deepcopy(human_layer)
        if entry.get("entry_type") == "narrative":
            human.setdefault("propp_sequence", deepcopy(entry.get("propp_sequence")))
            human.setdefault("atu_types", deepcopy(entry.get("atu_types", [])))
            human.setdefault("motifs", deepcopy(entry.get("motifs", [])))
        result: dict[str, Any] = {"entry_id": entry_id, "human": human}
        if include_machine:
            result["machine"] = deepcopy(machine_layer)
        return result

    def classifier_features(
        self, entry_id: str, *, include_machine: bool = False
    ) -> tuple[list[str], list[str]]:
        """Return motif and Propp features; machine values are opt-in only."""
        annotations = self.annotations(entry_id, include_machine=include_machine)
        human = annotations["human"]
        motifs = list(human.get("motifs") or [])
        propp = list(human.get("propp_sequence") or [])
        if include_machine:
            machine = annotations.get("machine", {})
            machine_motifs = machine.get("motifs", []) if isinstance(machine, dict) else []
            machine_propp = machine.get("propp_sequence", []) if isinstance(machine, dict) else []
            if isinstance(machine_motifs, list) and all(
                isinstance(item, str) for item in machine_motifs
            ):
                motifs = list(dict.fromkeys([*motifs, *machine_motifs]))
            if (
                not propp
                and isinstance(machine_propp, list)
                and all(isinstance(item, str) for item in machine_propp)
            ):
                propp = list(machine_propp)
        return motifs, propp
