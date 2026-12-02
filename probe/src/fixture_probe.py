"""Compile and execute only pinned, trusted source fixtures in the real host."""

import json
import math


def compile_fixture(name):
    """Use the ordinary upstream source-first Forge API."""
    from _forge_fixture_sources import SOURCES
    from forge.forge import Forge

    ir = Forge().load_model(SOURCES[name], filename=f"<bundled:{name}>")
    return json.dumps(ir.to_dict(), sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def execute_fixture(mode):
    """Run the actual shared Forge backend through the existing WIT bridge."""
    from _forge_host import call
    from _forge_fixture_sources import SOURCES
    from forge.forge import Forge
    from forge import ForgeError
    from forge.backend.solidcraft import EmbeddedConnector, SolidCraftBackend

    sources = {
        "forge-box": b"from forge import Box\nmodel = Box(60,40,10)",
        "forge-parameter-box": SOURCES["ir-parameter-box"],
        "forge-parameter-edit": SOURCES["ir-parameter-box"],
        "forge-plate": SOURCES["ir-parameter-plate"],
        "forge-component": SOURCES["ir-component-context"],
        "forge-rollback": b"from forge import Box\nmodel = Box(60,40,10)",
        "forge-denied": b"from forge import Sphere\nmodel = Sphere(5)",
    }
    forge = Forge()
    backend = SolidCraftBackend(connector=EmbeddedConnector(call))
    forge.configure_backend(backend)
    ir = forge.load_model(sources[mode], filename=f"<bundled:{mode}>")
    with forge:
        try:
            result = forge.execute(ir)
        except ForgeError as error:
            if mode != "forge-denied":
                raise
            assert error.code == "BACKEND_PERMISSION_DENIED", error.to_dict()
            assert error.details["operation"] == "solid.sphere", error.to_dict()
            # Preserve the typed Python diagnostic and fail the host entry.
            raise
        if mode == "forge-denied":
            raise AssertionError("Disallowed command unexpectedly succeeded")
        if mode == "forge-rollback":
            raise ValueError("Forge rollback probe")
        before = forge.measure()
        assert all(body.closed for body in before)
        volumes = sorted(body.volume_mm3 for body in before)
        expected = {
            "forge-box": [24000],
            "forge-parameter-box": [30780],
            "forge-parameter-edit": [30780],
            "forge-plate": [24000 - 160 * math.pi],
            "forge-component": [1000, 500 * math.pi, 24000],
        }[mode]
        assert len(volumes) == len(expected), (volumes, expected)
        assert all(math.isclose(a, b, rel_tol=1e-6) for a, b in zip(volumes, expected)), (volumes, expected)
        if mode == "forge-parameter-edit":
            changed = json.loads(call("parameters.change", json.dumps({
                "name": "width_mm", "expression": 80,
            })))
            assert changed["errors"] == [] and changed["recomputed"] >= 1, changed
            (after,) = forge.measure()
            assert after.closed and after.name == before[0].name
            assert math.isclose(after.volume_mm3, 74 * 77 * 10, rel_tol=1e-6)
            volumes = [after.volume_mm3]
        if mode == "forge-component":
            (part,) = result.created_components
            tree = json.loads(call("component.list", "{}"))
            nodes = {node["id"]: node for node in tree["components"]}
            assert tree["active"] == 0 and set(nodes) == {0, part.component}
            assert set(nodes[part.component]["bodies"]) == set(part.bodies)
            (occurrence,) = nodes[part.component]["occurrences"]
            assert occurrence["id"] == part.occurrence
            assert len(nodes[0]["bodies"]) == 1
        if mode == "forge-plate":
            assert len(result.created_sketches) == 1
            assert len(result.created_bodies) == 1

    return json.dumps({
        "forge": True,
        "bodies": list(result.created_bodies),
        "native_calls": len(backend.last_commands),
        "simulated": result.simulated,
        "trace": list(backend.trace),
        "volumes": volumes,
    })


def verify_memory_diagnostics():
    """Exercise the real upstream structured diagnostics without host I/O."""
    from forge import ForgeError
    from forge.forge import Forge

    cases = (
        (b"from forge import Box\nmodel = Box(\n", "MODEL_SYNTAX_ERROR", 2),
        (b"from forge import MissingSymbol\n", "API_SYMBOL_UNAVAILABLE", 1),
        (b"raise RuntimeError('failed')\n", "MODEL_EXECUTION_ERROR", 1),
        (b"from forge import Box\nmodel = Box(0, 2, 3)\n", "INVALID_DIMENSION", 2),
        (b"from forge import Box\nwidth_mm=60\nwidth_mm=40\nmodel=Box(width_mm,40,10)\n",
         "PARAMETER_REASSIGNMENT", 3),
    )
    failures = []
    for source, code, line in cases:
        try:
            Forge().load_model(source, filename="document://test/model.py")
        except ForgeError as error:
            diagnostic = error.to_dict()
            location = error.location or {}
            if (error.code != code
                    or location.get("path") != "document://test/model.py"
                    or location.get("line") != line):
                cause = error.__cause__
                frames = []
                tb = (cause or error).__traceback__
                while tb is not None:
                    frames.append([tb.tb_frame.f_code.co_filename, tb.tb_lineno])
                    tb = tb.tb_next
                failures.append({
                    "expected": [code, line],
                    "actual": diagnostic,
                    "cause_type": type(cause).__name__,
                    "cause_filename": getattr(cause, "filename", None),
                    "cause_lineno": getattr(cause, "lineno", None),
                    "cause_name": getattr(cause, "name", None),
                    "cause_message": str(cause),
                    "frames": frames,
                })
        else:
            failures.append({"expected": [code, line], "actual": "success"})
    if failures:
        raise AssertionError(json.dumps(failures, ensure_ascii=True, sort_keys=True))
    return "ok"
