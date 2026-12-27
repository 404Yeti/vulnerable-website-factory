#!/usr/bin/env python3
"""Validate the chassis module registry without changing lab generation.

The registry describes modules and the nine existing applications. new_lab.py still
writes those applications from the current family overlays.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_REGISTRY = ROOT / "assets" / "modules" / "registry.json"
SCHEMA_NAME = "module-registry.schema.json"
SCOPES = {"shared", "workspace", "runtime"}
CONFIG_TYPES = {"integer", "string", "boolean"}

try:
    import validate_artifacts
except ImportError:  # imported as scripts.module_registry
    from . import validate_artifacts


def load_registry(path: Path = DEFAULT_REGISTRY) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def schema_errors(registry: dict) -> list[str]:
    """Return JSON Schema shape errors using the same subset as the artifact validator."""
    schema = validate_artifacts.load_schema(SCHEMA_NAME)
    return validate_artifacts.validate_shape(registry, schema)


def validate_registry(registry: dict) -> list[str]:
    errors: list[str] = [
        f"invalid configuration: {problem}" for problem in schema_errors(registry)
    ]
    if registry.get("version") != 1:
        errors.append("invalid configuration: registry version must be 1")
    modules = registry.get("modules")
    applications = registry.get("applications")
    if not isinstance(modules, list) or not modules:
        return errors + ["invalid configuration: modules must be a non-empty list"]
    if not isinstance(applications, list):
        return errors + ["invalid configuration: applications must be a list"]

    seen: set[str] = set()
    for module in modules:
        errors.extend(_module_errors(module, seen))
    known = {module.get("id") for module in modules if isinstance(module, dict)}
    for module in modules:
        if not isinstance(module, dict):
            continue
        for needed in module.get("requires") or []:
            if needed not in known:
                errors.append(f"missing dependency: {module.get('id')} requires unknown module {needed}")
    for app in applications:
        if not isinstance(app, dict):
            errors.append("invalid configuration: application must be an object")
            continue
        errors.extend(validate_application(registry, app))
    return errors


def validate_application(registry: dict, app: dict) -> list[str]:
    errors: list[str] = []
    modules = {
        module["id"]: module
        for module in registry.get("modules", [])
        if isinstance(module, dict) and isinstance(module.get("id"), str)
    }
    selected = app.get("modules")
    if not isinstance(selected, list) or not selected:
        return ["invalid configuration: application modules must be a non-empty list"]
    chosen: list[dict] = []
    for module_id in selected:
        module = modules.get(module_id)
        if module is None:
            errors.append(f"invalid configuration: unknown module {module_id}")
            continue
        chosen.append(module)
        for needed in module.get("requires") or []:
            if needed not in selected:
                errors.append(f"missing dependency: {module_id} requires {needed}")
    errors.extend(_config_errors(chosen, app.get("config")))
    errors.extend(_route_conflicts(chosen))
    return errors


def _module_errors(module: object, seen: set[str]) -> list[str]:
    if not isinstance(module, dict):
        return ["invalid configuration: module must be an object"]
    errors: list[str] = []
    module_id = module.get("id")
    if not isinstance(module_id, str) or not module_id:
        return ["invalid configuration: module id is required"]
    if module_id in seen:
        errors.append(f"invalid configuration: duplicate module {module_id}")
    seen.add(module_id)
    for key in ("version", "requires", "config", "tables", "routes", "views", "tests"):
        if key not in module:
            errors.append(f"invalid configuration: {module_id} missing {key}")
    if not isinstance(module.get("requires"), list):
        errors.append(f"invalid configuration: {module_id} requires must be a list")
    if not isinstance(module.get("config"), dict):
        errors.append(f"invalid configuration: {module_id} config must be an object")
    else:
        for name, spec in module["config"].items():
            if not isinstance(spec, dict) or spec.get("type") not in CONFIG_TYPES:
                errors.append(f"invalid configuration: {module_id}.{name} has an unknown type")
    tables = module.get("tables")
    if not isinstance(tables, list):
        errors.append(f"invalid configuration: {module_id} tables must be a list")
    else:
        for table in tables:
            if not isinstance(table, dict) or not table.get("name"):
                errors.append(f"invalid configuration: {module_id} table needs a name")
                continue
            if table.get("scope") not in SCOPES:
                errors.append(
                    f"undeclared data scope: {module_id}.{table.get('name')} must be shared, workspace or runtime"
                )
    routes = module.get("routes")
    if not isinstance(routes, list):
        errors.append(f"invalid configuration: {module_id} routes must be a list")
    else:
        for route in routes:
            if not isinstance(route, dict) or route.get("method") not in {"GET", "POST"}:
                errors.append(f"invalid configuration: {module_id} route needs GET or POST")
                continue
            path = route.get("path")
            if not isinstance(path, str) or not path.startswith("/"):
                errors.append(f"invalid configuration: {module_id} route path must start with /")
            if route.get("owner") != module_id:
                errors.append(f"invalid configuration: {module_id} does not own {path}")
    if not isinstance(module.get("tests"), list) or not module.get("tests"):
        errors.append(f"invalid configuration: {module_id} needs a functional test contract")
    implementation = module.get("implementation")
    if implementation is not None:
        if not isinstance(implementation, str) or not implementation:
            errors.append(f"invalid configuration: {module_id} implementation must be a path")
        elif not (ROOT / implementation).is_file():
            errors.append(f"invalid configuration: {module_id} implementation is missing")
    return errors


def _config_errors(modules: list[dict], config: object) -> list[str]:
    if config is None:
        config = {}
    if not isinstance(config, dict):
        return ["invalid configuration: application config must be an object"]
    declared = {module["id"]: module.get("config") or {} for module in modules}
    errors: list[str] = []
    for module_id, values in config.items():
        if module_id not in declared:
            errors.append(f"invalid configuration: {module_id} is not selected")
            continue
        if not isinstance(values, dict):
            errors.append(f"invalid configuration: {module_id} config must be an object")
            continue
        spec = declared[module_id]
        for key, value in values.items():
            field = spec.get(key)
            if not isinstance(field, dict):
                errors.append(f"invalid configuration: {module_id}.{key} is not declared")
                continue
            errors.extend(_value_errors(f"{module_id}.{key}", field, value))
    return errors


def _value_errors(label: str, field: dict, value: object) -> list[str]:
    kind = field.get("type")
    if kind == "integer" and (not isinstance(value, int) or isinstance(value, bool)):
        return [f"invalid configuration: {label} must be an integer"]
    if kind == "string" and not isinstance(value, str):
        return [f"invalid configuration: {label} must be a string"]
    if kind == "boolean" and not isinstance(value, bool):
        return [f"invalid configuration: {label} must be a boolean"]
    if kind == "integer":
        if "minimum" in field and value < field["minimum"]:
            return [f"invalid configuration: {label} is below the minimum"]
        if "maximum" in field and value > field["maximum"]:
            return [f"invalid configuration: {label} is above the maximum"]
    if "enum" in field and value not in field["enum"]:
        return [f"invalid configuration: {label} is not an allowed value"]
    return []


def _route_conflicts(modules: list[dict]) -> list[str]:
    claimed: dict[tuple[str, str], str] = {}
    errors: list[str] = []
    for module in modules:
        for route in module.get("routes") or []:
            if not isinstance(route, dict):
                continue
            key = (str(route.get("method")), str(route.get("path")))
            owner = claimed.get(key)
            if owner and owner != module.get("id"):
                errors.append(
                    f"conflicting route: {key[0]} {key[1]} is owned by {owner} and {module.get('id')}"
                )
            else:
                claimed[key] = str(module.get("id"))
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    args = parser.parse_args(argv)
    errors = validate_registry(load_registry(args.registry))
    if errors:
        print("\n".join(errors))
        return 1
    print(f"OK  {args.registry}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
