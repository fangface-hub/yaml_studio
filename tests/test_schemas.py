from jsonschema.exceptions import ValidationError
from jsonschema.validators import validator_for
import pytest

from yaml_studio.schemas import SCHEMAS


def _validate(name, instance):
    schema = next(item for item in SCHEMAS if item.name == name).load()
    validator_for(schema)(schema).validate(instance)


def test_builtin_schemas_are_unique_and_loadable():
    assert len({schema.name for schema in SCHEMAS}) == len(SCHEMAS)
    for schema in SCHEMAS:
        definition = schema.load()
        assert definition["type"] == "object"
        assert definition["title"]
        validator_for(definition).check_schema(definition)


def test_known_formats_and_supported_kubernetes_versions_are_registered():
    names = {schema.name for schema in SCHEMAS}
    assert "Docker Compose (Compose Specification)" in names
    assert "GitHub Actions workflow" in names
    assert {"Kubernetes 1.32", "Kubernetes 1.33", "Kubernetes 1.34"} <= names


def test_builtin_schemas_validate_representative_documents():
    _validate("Docker Compose (Compose Specification)", {
        "services": {"web": {"image": "nginx:latest"}}
    })
    _validate("Kubernetes 1.34", {
        "apiVersion": "apps/v1",
        "kind": "Deployment",
        "metadata": {"name": "web"},
        "spec": {},
    })
    _validate("Kubernetes 1.34", {
        "apiVersion": "v1",
        "kind": "Pod",
        "metadata": {"generateName": "worker-"},
    })
    _validate("GitHub Actions workflow", {
        "on": "push",
        "jobs": {"build": {"runs-on": "ubuntu-latest"}},
    })


@pytest.mark.parametrize(
    ("name", "instance"),
    [
        ("Docker Compose (Compose Specification)", {}),
        ("Docker Compose (Compose Specification)", {"services": {}}),
        ("Kubernetes 1.34", {"apiVersion": "v1", "kind": "Pod"}),
        ("GitHub Actions workflow", {"jobs": {}}),
    ],
)
def test_builtin_schemas_reject_missing_required_structure(name, instance):
    with pytest.raises(ValidationError):
        _validate(name, instance)
