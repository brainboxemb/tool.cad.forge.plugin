//! Fixed-source experimental standard-library and WIT bridge probes.
use crate::{craft::plugin::types::PluginError, invalid, run};
use rustpython_vm::InterpreterBuilder;
use serde_json::{Value, json};

pub fn configure(builder: InterpreterBuilder) -> InterpreterBuilder {
    let def = _forge_host::module_def(&builder.ctx);
    let builder = builder.add_native_module(def);
    #[cfg(feature = "native-stdlib")]
    let builder = {
        let defs = rustpython_stdlib::stdlib_module_defs(&builder.ctx);
        builder.add_native_modules(&defs)
    };
    builder.add_frozen_modules(rustpython_vm::py_freeze!(dir = "runtime_lib"))
}

pub fn execute(entry: &str, params: &str) -> Result<String, PluginError> {
    let params: Value = serde_json::from_str(params).map_err(|e| invalid("params", e))?;
    let mode = params["mode"].as_str().ok_or_else(|| invalid("mode", "required"))?;
    let source = match (entry, mode) {
        ("runtime-import", "ast") => "import ast; t=ast.parse('x=2+3'); n={}; exec(compile(t, '<ast>', 'exec'), n); assert n['x']==5; result='ok'",
        ("runtime-import", "enum") => "from enum import Enum; E=Enum('E', {'A': 1}); assert E.A.value==1; result='ok'",
        ("runtime-import", "typing") => "from typing import Any, Protocol; result='ok'",
        ("runtime-import", "dataclasses") => "from dataclasses import dataclass; exec('@dataclass\\nclass C:\\n    value: int'); assert C(42).value==42; result='ok'",
        ("runtime-import", "json") => "import encodings; import json; assert bytes([0, 233, 255]).decode('latin1').encode('latin1')==bytes([0, 233, 255]); assert json.loads(json.dumps({'x': [1,2]}))=={'x':[1,2]}; result='ok'",
        ("runtime-import", "contextlib") => "from contextlib import contextmanager, suppress; ns={}; exec('@contextmanager\\ndef scope():\\n    yield 42', globals(), ns); exec('with ns[\"scope\"]() as value:\\n    assert value==42'); exec('with suppress(ValueError):\\n    raise ValueError(\"probe\")'); result='ok'",
        ("runtime-import", "contextvars") => "from contextvars import ContextVar; v=ContextVar('v', default=1); t=v.set(2); assert v.get()==2; v.reset(t); assert v.get()==1; result='ok'",
        ("runtime-import", "math") => "import math; assert math.sqrt(9)==3; assert math.isqrt(10**80)==10**40; assert math.gcd(10**40, 15)==5; result='ok'",
        ("runtime-import", "pathlib") => "exec(\"try:\\n import pathlib\\nexcept ImportError as e:\\n assert 'no os specific module found' in str(e), str(e)\\n result='unsupported-os-module'\\nelse:\\n raise AssertionError('Standalone pathlib unexpectedly available')\")",
        ("runtime-import", "logging") => "exec(\"try:\\n import logging\\nexcept ImportError as e:\\n assert 'no os specific module found' in str(e), str(e)\\n result='unsupported-os-module'\\nelse:\\n raise AssertionError('Standalone logging unexpectedly available')\")",
        ("runtime-import", "memory-io") => "from _io import BytesIO, StringIO; b=BytesIO(); b.write(bytes([0,233,255])); b.seek(0); assert b.read()==bytes([0,233,255]); s=StringIO(); s.write('Forge'); s.seek(0); assert s.read()=='Forge'; result='ok'",
        ("runtime-import", "memory-diagnostics") => "import encodings; from _forge_fixture_probe import verify_memory_diagnostics; result=verify_memory_diagnostics()",
        ("runtime-import", "sandbox") => include_str!("sandbox.py"),
        ("runtime-import", "forge-import") => "from forge import Box, Sketch, Component; result='ok'",
        ("bridge", "box") => "from _forge_host import call; result=call('solid.box', '{\"length\":60,\"width\":40,\"height\":10}')",
        ("bridge", "invalid") => "from _forge_host import call; result=call('solid.box', '{\"length\":{},\"width\":40,\"height\":10}')",
        ("bridge", "denied") => "from _forge_host import call; result=call('solid.sphere', '{\"radius\":10}')",
        ("bridge", "rollback") => "from _forge_host import call; call('solid.box', '{\"length\":60,\"width\":40,\"height\":10}'); raise ValueError('bridge rollback probe')",
        ("bridge", "forge-box" | "forge-parameter-box" | "forge-rollback" | "forge-denied" | "forge-parameter-edit" | "forge-plate" | "forge-component") => {
            // Fixed schema enum and immutable bundled sources only.
            let source = format!("import encodings; from _forge_fixture_probe import execute_fixture; result=execute_fixture({mode:?})");
            let result = run(&source, true)?.ok_or_else(|| invalid("python", "result missing"))?;
            let result: Value = serde_json::from_str(&result).map_err(|e| invalid("forge", e))?;
            return Ok(result.to_string());
        },
        ("runtime-import", "ir-absolute-box" | "ir-component-context" | "ir-extrude-cut" | "ir-parameter-box" | "ir-parameter-plate" | "ir-sketch-plate" | "ir-parameter-plate-function" | "ir-component-parameter-model" | "ir-shape-pattern-feature" | "ir-fillet-vertical" | "ir-chamfer-asymmetric") => {
            // Fixed schema enum only; never execute caller-provided Python.
            let source = format!("import encodings; from _forge_fixture_probe import compile_fixture; result=compile_fixture({mode:?})");
            let result = run(&source, true)?.ok_or_else(|| invalid("python", "result missing"))?;
            let ir: Value = serde_json::from_str(&result).map_err(|e| invalid("ir", e))?;
            return Ok(json!({"module": mode, "ir": ir, "canonical_ir": result}).to_string());
        },
        _ => return Err(invalid("mode", "unknown fixed probe")),
    };
    let result = run(source, true)?.ok_or_else(|| invalid("python", "result missing"))?;
    if entry == "bridge" {
        // Return the actual WIT reply to the caller, not an invented result.
        let native: Value = serde_json::from_str(&result).map_err(|e| invalid("reply", e))?;
        return Ok(json!({"bridge": true, "native": native}).to_string());
    }
    Ok(json!({"module": mode, "result": result}).to_string())
}

#[rustpython_vm::pymodule]
mod _forge_host {
    use crate::craft::plugin::{commands, types::PluginError};
    use rustpython_vm::{PyResult, VirtualMachine};

    #[pyfunction]
    fn call(name: String, args: String, vm: &VirtualMachine) -> PyResult<String> {
        // The real SolidCraft manifest allowlist is authoritative. There is
        // no access to the OS, arbitrary host services or alternate transport.
        commands::run(&name, &args).map_err(|error| match error {
            PluginError::PermissionDenied(message) => vm.new_exception_msg(vm.ctx.exceptions.permission_error.to_owned(), message.into()),
            other => vm.new_runtime_error(format!("SolidCraft command error: {other:?}")),
        })
    }
}
