"""Compile and execute only pinned, trusted source fixtures in the real host."""

import json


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
    return json.dumps({
        "forge": True,
        "bodies": list(result.created_bodies),
        "native_calls": len(backend.last_commands),
        "simulated": result.simulated,
        "trace": list(backend.trace),
    })
