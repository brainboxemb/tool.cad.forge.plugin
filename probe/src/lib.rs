wit_bindgen::generate!({ path: "../plugin/wit", world: "command-plugin" });

use craft::plugin::types::{FieldFailure, PluginError};
use exports::craft::plugin::entry::Guest;
use rustpython_vm::{Interpreter, compiler::Mode};
use serde_json::{Value, json};

struct Plugin;

impl Guest for Plugin {
    fn execute(entry: String, params: String) -> Result<String, PluginError> {
        if entry != "probe" {
            return Err(invalid("entry", "unknown entry"));
        }
        let params: Value = serde_json::from_str(&params).map_err(|e| invalid("params", e))?;
        let source = match params["mode"].as_str().unwrap_or("success") {
            "success" => include_str!("probe.py"),
            "exception" => "raise ValueError('fixed exception probe')",
            _ => return Err(invalid("mode", "unknown probe")),
        };
        run(source)?;
        Ok(json!({"interpreter": "RustPython", "version": "0.5.0",
                  "arithmetic": true, "functions": true, "collections": true,
                  "caught_exception": true}).to_string())
    }
}

fn run(source: &str) -> Result<(), PluginError> {
    let mut settings = rustpython_vm::Settings::default();
    // Fixed source only. A deterministic seed is not suitable for untrusted scripts.
    settings.hash_seed = Some(0);
    settings.isolated = true;
    settings.ignore_environment = true;
    settings.install_signal_handlers = false;
    settings.path_list.clear();
    Interpreter::without_stdlib(settings).enter(|vm| {
        let scope = vm.new_scope_with_builtins();
        let code = vm.compile(source, Mode::Exec, "<fixed-probe>".to_owned())
            .map_err(|e| invalid("python", format!("compile failed: {e:?}")))?;
        vm.run_code_obj(code, scope)
            .map_err(|_| invalid("python", "Python execution raised"))?;
        Ok(())
    })
}

fn invalid(field: &str, reason: impl ToString) -> PluginError {
    PluginError::InvalidInput(FieldFailure { field: field.into(), reason: reason.to_string() })
}

export!(Plugin);
