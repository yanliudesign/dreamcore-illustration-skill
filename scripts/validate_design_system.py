#!/usr/bin/env python3
"""Validate the dreamcore design-system catalogs and behavioral eval fixtures."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path


CATALOGS = (
    "applications.json", "dream-mechanisms.json", "compositions.json",
    "palettes.json", "typography.json", "rhythm.json", "series.json",
    "deliverables.json", "technology.json",
)


def load(path: Path):
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def ids(data, label):
    values = [item["id"] for item in data.get("items", [])]
    assert values, f"{label}: items must not be empty"
    assert len(values) == len(set(values)), f"{label}: duplicate id"
    return set(values)


def main(root: Path) -> None:
    design = root / "design-system"
    for name in CATALOGS:
        assert (design / name).is_file(), f"missing design-system/{name}"

    applications = load(design / "applications.json")
    mechanisms = load(design / "dream-mechanisms.json")
    compositions = load(design / "compositions.json")
    palettes = load(design / "palettes.json")
    typography = load(design / "typography.json")
    rhythm = load(design / "rhythm.json")
    series = load(design / "series.json")
    deliverables = load(design / "deliverables.json")
    technology = load(design / "technology.json")

    app_ids = ids(applications, "applications")
    mechanism_ids = ids(mechanisms, "dream-mechanisms")
    composition_ids = ids(compositions, "compositions")
    palette_ids = ids(palettes, "palettes")
    rhythm_ids = ids(rhythm, "rhythm")
    assert applications["default"] in app_ids
    assert applications.get("default_ratio") == "3:4"
    assert applications.get("ratio_policy")
    assert all(app.get("default_ratio") == "3:4" for app in applications["items"])
    assert mechanisms["default"] in mechanism_ids
    assert compositions["default"] in composition_ids
    assert palettes["default"] in palette_ids
    assert rhythm["default"] in rhythm_ids

    for app in applications["items"]:
        assert set(app["recommended_compositions"]) <= composition_ids, app["id"]
        assert set(app["recommended_mechanisms"]) <= mechanism_ids, app["id"]

    hex_color = re.compile(r"^#[0-9A-Fa-f]{6}$")
    for palette in palettes["items"]:
        assert all(hex_color.match(value) for value in palette["roles"].values()), palette["id"]
        assert set(palette["roles"]) == {"field", "light", "primary", "secondary", "dark", "accent"}, palette["id"]
    grammar = palettes.get("family_grammar", {})
    assert set(grammar) == {"substrate", "spatial_color", "memory_color", "dark_anchor", "ritual_accent"}
    for role in grammar.values():
        low, high = role["target_percent"]
        assert 0 <= low <= high <= 100
    assert palettes.get("continuity_rules")

    family_ids = {item["id"] for item in typography["families"]}
    pairing_ids = {item["id"] for item in typography["pairings"]}
    assert typography["default_pairing"] in pairing_ids
    layout_ids = {item["id"] for item in typography.get("layout_strategies", [])}
    assert typography.get("default_layout_strategy") in layout_ids
    assert len(layout_ids) >= 5
    assert all(item.get("scripts") and item.get("fallbacks") for item in typography["families"])
    for pairing in typography["pairings"]:
        assert pairing["primary"] in family_ids and pairing["support"] in family_ids, pairing["id"]
        assert pairing.get("best_for") and pairing.get("hierarchy"), pairing["id"]
    assert set(typography.get("application_defaults", {}).values()) <= pairing_ids
    assert set(typography.get("application_defaults", {})) == app_ids
    assert typography.get("bilingual_rules", {}).get("max_families") == 2
    assert typography.get("integration_rules", {}).get("copy_priority")
    assert all(item.get("behavior") and item.get("guardrail") for item in typography["layout_strategies"])

    for profile in rhythm["items"]:
        low, high = profile["negative_space_percent"]
        assert 0 <= low <= high <= 100, profile["id"]
    assert series["rules"]["minimum_variable_changes_per_asset"] >= 2

    technology_ids = ids(technology, "technology")
    assert technology["default"] in technology_ids
    assert technology.get("activation")
    shared_technology = technology.get("shared_rules", {})
    assert shared_technology.get("core_translation")
    assert shared_technology.get("default_character") == "none"
    assert shared_technology.get("avoid")
    for route in technology["items"]:
        assert route.get("triggers") and route.get("principle"), route["id"]
        assert route.get("spatial_metaphors") and route.get("preferred_anchors"), route["id"]
        assert route.get("avoid"), route["id"]

    deliverable_ids = ids(deliverables, "deliverables")
    assert deliverables.get("activation") == "explicit_request_only"
    assert deliverables["default"] in deliverable_ids
    routed_apps = set()
    for item in deliverables["items"]:
        assert item["final_artifacts"] and item["native_requirements"], item["id"]
        assert set(item["applications"]) <= app_ids, item["id"]
        routed_apps.update(item["applications"])
    assert routed_apps == app_ids, f"unrouted applications: {sorted(app_ids - routed_apps)}"

    evals = load(root / "evals" / "evals.json")
    eval_ids = [case["id"] for case in evals["cases"]]
    assert len(eval_ids) == len(set(eval_ids)) and eval_ids
    for case in evals["cases"]:
        assert case["expected_application"] in app_ids, case["id"]
        assert case["must_include"] and case["must_avoid"], case["id"]
        if case.get("expected_domain") == "technology":
            assert case.get("expected_technology_route") in technology_ids, case["id"]

    skill = (root / "SKILL.md").read_text(encoding="utf-8")
    for name in CATALOGS:
        assert f"design-system/{name}" in skill, f"SKILL.md does not route to {name}"
    assert "references/tech-dreamcore.md" in skill
    print(f"OK: {len(CATALOGS)} catalogs, {len(evals['cases'])} eval cases")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parents[1]))
