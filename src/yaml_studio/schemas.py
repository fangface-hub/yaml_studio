"""Built-in JSON Schema catalog."""

from __future__ import annotations

import json
from dataclasses import dataclass
from importlib.resources import files
from typing import Any


@dataclass(frozen=True)
class SchemaDefinition:
    name: str
    filename: str

    def load(self) -> dict[str, Any]:
        resource = files("yaml_studio").joinpath("schemas", self.filename)
        return json.loads(resource.read_text(encoding="utf-8"))

    def __str__(self) -> str:
        return self.name


SCHEMAS = (
    SchemaDefinition("Docker Compose (Compose Specification)", "docker-compose.json"),
    SchemaDefinition("Kubernetes 1.32", "kubernetes-1.32.json"),
    SchemaDefinition("Kubernetes 1.33", "kubernetes-1.33.json"),
    SchemaDefinition("Kubernetes 1.34", "kubernetes-1.34.json"),
    SchemaDefinition("GitHub Actions workflow", "github-actions.json"),
)
