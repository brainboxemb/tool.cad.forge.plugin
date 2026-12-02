wit_bindgen::generate!({ path: "../plugin/wit", world: "command-plugin" });

use craft::plugin::log::{self, Level};
use craft::plugin::types::{FieldFailure, PluginError};
use exports::craft::plugin::entry::Guest;
use rustpython_vm::{AsObject, Interpreter, compiler::Mode};
use serde_json::{Value, json};

#[cfg(feature = "runtime-probe")]
mod runtime;

struct Plugin;

impl Guest for Plugin {
    fn execute(entry: String, params: String) -> Result<String, PluginError> {
        std::panic::set_hook(Box::new(|info| log::log(Level::Error, &format!("Rust panic: {info}"))));
        log::log(Level::Info, "probe: entry");
        #[cfg(feature = "runtime-probe")]
        if entry == "runtime-import" || entry == "bridge" {
            return runtime::execute(&entry, &params);
        }
        if entry != "probe" {
            return Err(invalid("entry", "unknown entry"));
        }
        let params: Value = serde_json::from_str(&params).map_err(|e| invalid("params", e))?;
        let source = match params["mode"].as_str().unwrap_or("success") {
            "success" => include_str!("probe.py"),
            "exception" => "raise ValueError('fixed exception probe')",
            "frozen-import" => "from forge_probe_math import area; assert area(60, 40) == 2400; result = area(60, 40)",
            _ => return Err(invalid("mode", "unknown probe")),
        };
        let result = run(source, params["mode"] == "frozen-import")?;
        if let Some(result) = result {
            return Ok(json!({"frozen_import": true, "result": result}).to_string());
        }
        Ok(json!({"interpreter": "RustPython", "version": "0.5.0",
                  "arithmetic": true, "functions": true, "collections": true,
                  "caught_exception": true}).to_string())
    }
}

fn run(source: &str, read_result: bool) -> Result<Option<String>, PluginError> {
    log::log(Level::Info, "probe: settings");
    let mut settings = rustpython_vm::Settings::default();
    // Fixed source only. A deterministic seed is not suitable for untrusted scripts.
    settings.hash_seed = Some(0);
    settings.isolated = true;
    settings.ignore_environment = true;
    settings.install_signal_handlers = false;
    settings.path_list.clear();
    settings.import_site = false;
    settings.user_site_directory = false;
    settings.write_bytecode = false;
    settings.allow_external_library = false;
    log::log(Level::Info, "probe: initialize interpreter");
    let builder = Interpreter::builder(settings)
        .add_frozen_modules(rustpython_vm::py_freeze!(dir = "embedded"));
    #[cfg(feature = "runtime-probe")]
    let builder = runtime::configure(builder);
    builder.build().enter(|vm| {
        log::log(Level::Info, "probe: interpreter initialized");
        let scope = vm.new_scope_with_builtins();
        log::log(Level::Info, "probe: compile");
        let code = vm.compile(source, Mode::Exec, "<fixed-probe>".to_owned())
            .map_err(|e| invalid("python", format!("compile failed: {e:?}")))?;
        log::log(Level::Info, "probe: execute");
        vm.run_code_obj(code, scope.clone())
            .map_err(|error| {
                // Preserve stable error prefix for baseline tests; include the actual Python diagnostic.
                let detail = error.as_object().str(vm).ok()
                    .map(|s| s.to_string_lossy().into_owned()).unwrap_or_default();
                invalid("python", format!("Python execution raised: {detail}"))
            })?;
        log::log(Level::Info, "probe: completed");
        if read_result {
            let result = scope.globals.get_item("result", vm)
                .map_err(|_| invalid("python", "result missing"))?;
            let value = result.str(vm).map_err(|_| invalid("python", "result conversion failed"))?;
            return value.to_str().map(|s| Some(s.to_owned()))
                .ok_or_else(|| invalid("python", "result is not UTF-8"));
        }
        Ok(None)
    })
}

fn invalid(field: &str, reason: impl ToString) -> PluginError {
    PluginError::InvalidInput(FieldFailure { field: field.into(), reason: reason.to_string() })
}

export!(Plugin);
