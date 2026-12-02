"""Read-only, fixed bundled model source adapter; no OS or path grants."""


class BundledSource:
    """Supply the existing Forge loader's source and presence contract."""

    def __init__(self, name, data):
        self._name = name
        self._data = data

    def __str__(self):
        return f"<bundled:{self._name}>"

    def read_bytes(self):
        return self._data

    def stat(self):
        # Forge checks presence; the bytes are an actual bundled resource.
        return _SourceStat(len(self._data))


class _SourceStat:
    def __init__(self, size):
        self.st_size = size


def compile_fixture(name):
    """Invoke the shared local Forge compiler, returning actual semantic IR."""
    import json
    from _forge_fixture_sources import SOURCES
    from forge.model_compiler import compile_model_source

    source = BundledSource(name, SOURCES[name])
    ir = compile_model_source(source.read_bytes(), str(source))
    return json.dumps(ir.to_dict(), sort_keys=True, separators=(",", ":"), ensure_ascii=True)
