wit_bindgen::generate!({ path: "wit", world: "command-plugin" });

use craft::plugin::commands;
use craft::plugin::types::{FieldFailure, PluginError};
use exports::craft::plugin::entry::Guest;
use serde_json::{Value, json};

struct Plugin;

impl Guest for Plugin {
    fn execute(entry: String, params: String) -> Result<String, PluginError> {
        let params: Value = serde_json::from_str(&params).map_err(|e| invalid("params", e))?;
        match entry.as_str() {
            "version" => Ok(json!({
                "plugin": env!("CARGO_PKG_VERSION"), "wit": "0.2.0",
                "python": false
            }).to_string()),
            "box" => make_box(&params),
            _ => Err(invalid("entry", "unknown entry")),
        }
    }
}

fn make_box(params: &Value) -> Result<String, PluginError> {
    let length = dimension(params, "length", 60.0)?;
    let width = dimension(params, "width", 40.0)?;
    let height = dimension(params, "height", 10.0)?;
    let args = json!({"length": length, "width": width, "height": height});
    commands::run("solid.box", &args.to_string())?;
    if params["fail_after_edit"] == true {
        return Err(invalid("fail_after_edit", "deliberate rollback probe"));
    }
    Ok(json!({"dimensions": [length, width, height]}).to_string())
}

fn dimension(params: &Value, name: &str, default: f64) -> Result<f64, PluginError> {
    let value = match params.get(name) {
        None => default,
        Some(value) => value.as_f64().ok_or_else(|| invalid(name, "expected number"))?,
    };
    if !value.is_finite() || value <= 0.0 {
        return Err(invalid(name, "must be finite and positive"));
    }
    Ok(value)
}

fn invalid(field: &str, reason: impl ToString) -> PluginError {
    PluginError::InvalidInput(FieldFailure { field: field.into(), reason: reason.to_string() })
}

export!(Plugin);
