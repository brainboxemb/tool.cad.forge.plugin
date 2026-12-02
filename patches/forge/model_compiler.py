"""Compile trusted in-memory Forge source to the existing model IR.

Experimental extraction of the root-collection code in pinned S30 Forge._load_model.
The standalone file loader uses this same function; no geometry semantics are replaced.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from forge.frontend.authoring import collect_roots
from forge.frontend.component import Component, Occurrence
from forge.frontend.primitives2d.shape import Shape2D
from forge.frontend.primitives3d.shape import Shape
from forge.frontend.sketch import Sketch
from forge.ir.component import PlacementIR
from forge.ir.model import ModelIR
from forge.model_loader import load_source_bytes
from forge.shared.diagnostics import ForgeError

if TYPE_CHECKING:
    import logging


def compile_model_source(data: bytes, filename: str, *, logger: logging.Logger | None = None) -> ModelIR:
    """Load model intent from bytes; do not resolve paths, save or open a backend."""
    with collect_roots() as roots:
        loaded = load_source_bytes(data, filename)
        namespace = loaded.namespace
    if "model" not in namespace and roots:
        result = ModelIR(
            tuple(
                obj if isinstance(obj, PlacementIR) else obj.to_ir()
                for obj in roots.values()
                if isinstance(
                    obj,
                    (
                        Shape,
                        Shape2D,
                        Sketch,
                        Component,
                        Occurrence,
                        PlacementIR,
                    ),
                )
            )
        )
        if logger is not None:
            loaded.report_parameters(result, logger)
        return result
    if "model" not in namespace:
        raise ForgeError(
            "MODEL_MISSING",
            "Create a Shape, Shape2D or Sketch object in the model script.",
            "model_load",
        )
    model = namespace["model"]
    if isinstance(model, Occurrence):
        raise ForgeError(
            "INVALID_OCCURRENCE_SOURCE",
            "Select the component or use implicit roots for linked copies.",
            "model_load",
        )
    if not isinstance(model, (Shape, Shape2D, Sketch, Component)):
        raise ForgeError(
            "MODEL_INVALID_TYPE",
            "The variable model must contain a Shape, Shape2D or Sketch object.",
            "model_load",
            details={"actual_type": type(model).__name__},
        )
    if isinstance(model, Component) and roots.get(id(model)) is not model:
        raise ForgeError(
            "INVALID_COMPONENT_CONTEXT",
            "Select a component in the design root, not an escaped child.",
            "model_load",
        )
    intent = model.to_ir()
    actions = tuple(
        obj
        for obj in roots.values()
        if isinstance(obj, PlacementIR) and obj.target is intent
    )
    result = ModelIR((intent, *actions))
    if logger is not None:
        loaded.report_parameters(result, logger)
    return result
