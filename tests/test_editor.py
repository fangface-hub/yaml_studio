import tkinter as tk
from unittest.mock import patch

import pytest

from jsonyamlcore import load_document

from yaml_studio.app import CUSTOM_SCHEMA, NO_SCHEMA, YamlStudioApp
from yaml_studio.schemas import SCHEMAS


@pytest.fixture(scope="module")
def tk_root():
    try:
        root = tk.Tk()
    except tk.TclError as error:
        pytest.skip(f"Tk is unavailable: {error}")
    root.withdraw()
    try:
        yield root
    finally:
        if root.winfo_exists():
            root.destroy()


@pytest.fixture
def studio(tk_root):
    app = YamlStudioApp(tk_root)
    try:
        yield app
    finally:
        for child in tk_root.winfo_children():
            child.destroy()


def test_compose_services_can_be_built_incrementally(studio):
    studio.selected_schema.set(str(SCHEMAS[0]))
    studio._select_schema()
    editor = studio.editor
    editor.load({"networks": {}})
    editor.tree.selection_set(editor.tree.get_children("")[0])
    with patch("tkjsonyaml.editor._AddDialog") as dialog:
        dialog.return_value.result = ("services", {})
        editor._add_child_key()
        assert "services" in dialog.call_args.args[2]
        assert dialog.call_args.args[3]("services") == {}
    assert editor.data == {"networks": {}, "services": {}}
    assert "non-empty" in editor._status.get()

    with pytest.raises(ValueError, match="not of type 'object'"):
        editor._add_value(("services",), "app", "app")
    editor._add_value(("services",), "app", {})
    editor._add_value(("services", "app"), "image", "nginx:latest")
    assert editor.data == {
        "networks": {},
        "services": {"app": {"image": "nginx:latest"}},
    }
    assert editor._status.get() == ""


@pytest.mark.parametrize("extension", ["json", "yaml"])
def test_custom_schema_create_save_open_and_edit(studio, tmp_path, extension):
    editor = studio.editor
    editor.load({"key": "value"})
    studio.new_schema()
    studio.root.update()
    assert studio.selected_schema.get() == CUSTOM_SCHEMA
    assert not editor.schema_readonly
    assert editor.notebook.select() == str(editor._schema_tab)
    assert "SCHEMA definition (editable)" in studio.active_editor.get()
    assert "Untitled schema *" in studio.active_editor.get()

    editor._add_value((), "type", "object", schema_mode=True)
    editor._add_value((), "properties", {}, schema_mode=True)
    editor._add_value(("properties",), "port", {"type": "integer"}, schema_mode=True)
    path = tmp_path / f"schema.{extension}"
    with patch("yaml_studio.app.filedialog.asksaveasfilename", return_value=str(path)):
        assert studio.save_schema()
    assert load_document(path.read_text(encoding="utf-8"), extension) == {
        "type": "object", "properties": {"port": {"type": "integer"}}
    }
    assert editor.data == {"key": "value"}
    assert not studio._schema_is_dirty()

    editor._add_value((), "title", "Example", schema_mode=True)
    assert studio._schema_is_dirty()
    assert " *" in studio.active_editor.get()
    assert studio.save_schema()
    assert load_document(path.read_text(encoding="utf-8"), extension)["title"] == "Example"
    assert not studio._schema_is_dirty()

    studio.selected_schema.set(NO_SCHEMA)
    studio._select_schema()
    assert editor.schema is None
    with patch("yaml_studio.app.filedialog.askopenfilename", return_value=str(path)):
        studio.open_schema()
    assert editor.schema == {
        "type": "object", "title": "Example",
        "properties": {"port": {"type": "integer"}},
    }
    assert editor.data == {"key": "value"}
    assert not editor.schema_readonly
    assert not studio._schema_is_dirty()
    with pytest.raises(ValueError):
        editor._add_value((), "port", "not a number")
    editor.notebook.select(0)
    studio.root.update()
    assert "DOCUMENT data" in studio.active_editor.get()


def test_save_shortcut_targets_active_editor(studio):
    with patch.object(studio, "save_file") as save_document, \
         patch.object(studio, "save_schema") as save_schema:
        studio._save_active()
        save_document.assert_called_once()
        save_schema.assert_not_called()
        studio.new_schema()
        studio._save_active()
        save_schema.assert_called_once()
        save_document.assert_called_once()
        studio.editor.notebook.select(0)
        studio._save_active()
        assert save_document.call_count == 2


def test_unsaved_schema_switch_and_close_choices(studio, tmp_path):
    studio.new_schema()
    studio.editor._add_value((), "title", "Draft", schema_mode=True)
    studio.selected_schema.set(str(SCHEMAS[0]))
    with patch("yaml_studio.app.messagebox.askyesnocancel", return_value=None):
        studio._select_schema()
        assert studio.selected_schema.get() == CUSTOM_SCHEMA
        assert studio.editor.schema == {"title": "Draft"}
        with patch.object(studio.root, "destroy") as destroy:
            studio.close()
            destroy.assert_not_called()

    with patch("yaml_studio.app.messagebox.askyesnocancel", return_value=True), \
         patch("yaml_studio.app.filedialog.asksaveasfilename", return_value=""):
        studio.selected_schema.set(NO_SCHEMA)
        studio._select_schema()
        assert studio.selected_schema.get() == CUSTOM_SCHEMA
        assert studio.editor.schema == {"title": "Draft"}

    with patch("yaml_studio.app.messagebox.askyesnocancel", return_value=True), \
         patch("yaml_studio.app.filedialog.asksaveasfilename",
               return_value=str(tmp_path / "missing" / "draft.json")), \
         patch("yaml_studio.app.messagebox.showerror") as error:
        studio.selected_schema.set(NO_SCHEMA)
        studio._select_schema()
        error.assert_called_once()
        assert studio.selected_schema.get() == CUSTOM_SCHEMA
        assert studio.editor.schema == {"title": "Draft"}

    path = tmp_path / "draft.json"
    with patch("yaml_studio.app.messagebox.askyesnocancel", return_value=True), \
         patch("yaml_studio.app.filedialog.asksaveasfilename", return_value=str(path)):
        studio.selected_schema.set(str(SCHEMAS[0]))
        studio._select_schema()
    assert load_document(path.read_text(encoding="utf-8"), "json") == {"title": "Draft"}
    assert studio.editor.schema == SCHEMAS[0].load()
    assert studio.editor.schema_readonly

    studio.new_schema()
    with patch("yaml_studio.app.messagebox.askyesnocancel", return_value=False):
        studio.selected_schema.set(NO_SCHEMA)
        studio._select_schema()
    assert studio.editor.schema is None


def test_builtin_schema_can_be_saved_as_editable_copy(studio, tmp_path):
    studio.selected_schema.set(str(SCHEMAS[0]))
    studio._select_schema()
    original = SCHEMAS[0].load()
    path = tmp_path / "copy.json"
    with patch("yaml_studio.app.filedialog.asksaveasfilename", return_value=str(path)):
        assert studio.save_schema_as()
    assert not studio.editor.schema_readonly
    studio.editor._add_value((), "description", "A custom copy", schema_mode=True)
    assert SCHEMAS[0].load() == original
    assert studio.editor.schema != original
    assert studio._schema_is_dirty()


def test_schema_io_errors_leave_existing_schema_intact(studio, tmp_path):
    studio.new_schema()
    studio.editor._add_value((), "title", "Draft", schema_mode=True)
    invalid = tmp_path / "invalid.yaml"
    invalid.write_text("type: [\n", encoding="utf-8")
    with patch("yaml_studio.app.filedialog.askopenfilename", return_value=str(invalid)), \
         patch("yaml_studio.app.messagebox.askyesnocancel", return_value=False), \
         patch("yaml_studio.app.messagebox.showerror") as error:
        studio.open_schema()
    error.assert_called_once()
    assert studio.editor.schema == {"title": "Draft"}
    assert studio._schema_is_dirty()

    studio.path = tmp_path / "document.json"
    studio.path.write_text('{"keep": true}', encoding="utf-8")
    with patch("yaml_studio.app.messagebox.showerror") as error:
        assert not studio._save_schema_to(studio.path)
    error.assert_called_once()
    assert studio.path.read_text(encoding="utf-8") == '{"keep": true}'
    assert studio._schema_is_dirty()

    schema_path = tmp_path / "schema.json"
    assert studio._save_schema_to(schema_path)
    original = schema_path.read_text(encoding="utf-8")
    with patch("yaml_studio.app.messagebox.showerror") as error:
        studio._save_to(schema_path)
    error.assert_called_once()
    assert schema_path.read_text(encoding="utf-8") == original


def test_schema_selection_controls_validation_and_schema_editing(studio):
    editor = studio.editor
    assert studio.selected_schema.get() == NO_SCHEMA
    assert editor.schema is None
    assert not editor.show_schema
    assert str(editor._schema_tab) not in editor.notebook.tabs()
    assert not editor._show_schema_checkbox.winfo_manager()
    assert not editor._schema_readonly_checkbox.winfo_manager()

    editor.loads('{"arbitrary": [1, true, null]}', document_format="json")
    editor._add_value((), "extra", {"anything": "allowed"})
    expected = {"arbitrary": [1, True, None], "extra": {"anything": "allowed"}}
    assert editor.data == expected

    studio.selected_schema.set(str(SCHEMAS[0]))
    studio._select_schema()
    assert editor.data == expected
    assert editor.schema == SCHEMAS[0].load()
    assert editor.show_schema
    assert editor.schema_readonly
    assert str(editor._schema_tab) in editor.notebook.tabs()
    assert editor._status.get()
    editor.notebook.select(editor._schema_tab)
    editor._add_child_key()
    assert editor.schema == SCHEMAS[0].load()
    assert editor._status.get() == "Schema is read-only."
    with pytest.raises(ValueError):
        editor._add_value((), "services", "not an object")

    studio.selected_schema.set(str(SCHEMAS[1]))
    studio._select_schema()
    assert editor.schema == SCHEMAS[1].load()
    assert editor.data == expected

    studio.selected_schema.set(NO_SCHEMA)
    studio._select_schema()
    assert editor.schema is None
    assert not editor.show_schema
    assert str(editor._schema_tab) not in editor.notebook.tabs()
    assert editor.data == expected
    assert not editor._status.get()
    editor._add_value((), "services", "not an object")
    assert editor.data["services"] == "not an object"
    editor.loads("- arbitrary\n- yaml\n", document_format="yaml")
    editor._add_value((), None, {"nested": True})
    assert editor.data == ["arbitrary", "yaml", {"nested": True}]
