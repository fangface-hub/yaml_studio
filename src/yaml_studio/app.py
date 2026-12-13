"""Tkinter entry point for YAMLStudio."""

from __future__ import annotations

import copy
import tkinter as tk
from collections.abc import Mapping
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Any, Callable

from jsonschema.exceptions import SchemaError
from jsonyamlcore import dump_document, load_document, validate_data, validate_schema
from referencing.exceptions import Unresolvable
from ruamel.yaml import YAMLError
from tkjsonyaml import JsonYamlEditor

from yaml_studio.schemas import SCHEMAS


NO_SCHEMA = "None (no validation)"
CUSTOM_SCHEMA = "Custom schema"


def _same_schema(left: Any, right: Any) -> bool:
    if type(left) is not type(right):
        return False
    if isinstance(left, Mapping) and isinstance(right, Mapping):
        return left.keys() == right.keys() and all(
            _same_schema(left[key], right[key]) for key in left
        )
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(
            _same_schema(a, b) for a, b in zip(left, right)
        )
    return left == right


class StudioEditor(JsonYamlEditor):
    """Allow an empty Compose services mapping as an intermediate edit."""

    on_change: Callable[[], None] | None = None

    def _rebuild_tree(self) -> None:
        super()._rebuild_tree()
        if self.on_change is not None:
            self.on_change()

    def _check_structure(self, before: Any, candidate: Any, *, schema_mode: bool) -> None:
        try:
            super()._check_structure(before, candidate, schema_mode=schema_mode)
            if schema_mode:
                try:
                    validate_data(candidate, self.data)
                except Unresolvable as error:
                    raise ValueError(f"Schema reference cannot be resolved: {error}") from error
        except ValueError:
            schema = self.schema
            if (
                schema_mode
                or schema is None
                or schema.get("$id") != SCHEMAS[0].load().get("$id")
                or not isinstance(before, dict)
                or "services" in before
                or candidate != {**before, "services": {}}
            ):
                raise

            def signatures(data: Any) -> set[tuple]:
                return {
                    (tuple(error.absolute_path), error.validator, error.message)
                    for error in validate_data(schema, data)
                }

            new_errors = signatures(candidate) - signatures(before)
            if len(new_errors) != 1 or next(iter(new_errors))[:2] != (
                ("services",), "minProperties"
            ):
                raise


class YamlStudioApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.path: Path | None = None
        self.schema_path: Path | None = None
        self._saved_schema: Any = None
        self._current_schema = NO_SCHEMA
        self.selected_schema = tk.StringVar(value=NO_SCHEMA)
        self.active_editor = tk.StringVar()
        self.root.title("YAMLStudio")
        self.root.geometry("1100x720")
        self._create_menu()
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        schema_bar = ttk.Frame(root, padding=(8, 6))
        schema_bar.pack(fill="x")
        ttk.Label(schema_bar, text="Validation schema:").pack(side="left")
        self.schema_selector = ttk.Combobox(
            schema_bar,
            textvariable=self.selected_schema,
            values=[NO_SCHEMA, *[str(schema) for schema in SCHEMAS]],
            state="readonly",
            width=42,
        )
        self.schema_selector.pack(side="left", padx=(6, 0))
        self.schema_selector.bind("<<ComboboxSelected>>", self._select_schema)

        self.editor = StudioEditor(
            root,
            data={},
            document_format="yaml",
            schema_readonly=True,
            show_schema=False,
            show_schema_checkbox_visible=False,
            schema_readonly_checkbox_visible=False,
            yaml_options={"indent": {"mapping": 2, "sequence": 4, "offset": 2}},
        )
        self.editor.pack(fill="both", expand=True)
        self.editor.on_change = self._update_editor_labels
        self.editor.notebook.bind("<<NotebookTabChanged>>", self._update_editor_labels)
        ttk.Label(root, textvariable=self.active_editor, padding=(8, 4)).pack(
            before=self.editor, fill="x"
        )
        self._update_editor_labels()
        self._set_title()

    def _create_menu(self) -> None:
        menu = tk.Menu(self.root)
        file_menu = tk.Menu(menu, tearoff=False)
        file_menu.add_command(label="New", command=self.new_file, accelerator="Ctrl+N")
        file_menu.add_command(label="Open…", command=self.open_file, accelerator="Ctrl+O")
        file_menu.add_command(label="Save", command=self.save_file, accelerator="Ctrl+S")
        file_menu.add_command(label="Save As…", command=self.save_file_as)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.close)
        menu.add_cascade(label="Document", menu=file_menu)
        schema_menu = tk.Menu(menu, tearoff=False)
        schema_menu.add_command(label="New schema", command=self.new_schema)
        schema_menu.add_command(label="Open schema…", command=self.open_schema)
        schema_menu.add_command(
            label="Save schema", command=self.save_schema, accelerator="Ctrl+S"
        )
        schema_menu.add_command(label="Save schema as…", command=self.save_schema_as)
        menu.add_cascade(label="Schema", menu=schema_menu)
        self.root.configure(menu=menu)
        self.root.bind("<Control-n>", lambda _event: self.new_file())
        self.root.bind("<Control-o>", lambda _event: self.open_file())
        self.root.bind("<Control-s>", lambda _event: self._save_active())

    def _set_title(self) -> None:
        filename = self.path.name if self.path else "Untitled"
        self.root.title(f"{filename} — YAMLStudio")

    def _select_schema(self, _event: tk.Event | None = None) -> None:
        selected = self.selected_schema.get()
        if selected == self._current_schema:
            return
        schema = next((item for item in SCHEMAS if str(item) == selected), None)
        if selected != NO_SCHEMA and schema is None:
            self.selected_schema.set(self._current_schema)
            return
        if not self._confirm_schema_changes():
            self.selected_schema.set(self._current_schema)
            return
        if selected == NO_SCHEMA:
            self.editor.set_schema(None)
            self.editor.show_schema = False
        elif schema is not None:
            self.editor.set_schema(schema.load())
            self.editor.schema_readonly = True
            self.editor.show_schema = True
        self.schema_path = None
        self._saved_schema = None
        self._current_schema = selected
        self._update_schema_choices()
        self._update_editor_labels()

    def _update_schema_choices(self) -> None:
        values = [NO_SCHEMA, *[str(schema) for schema in SCHEMAS]]
        if self._current_schema == CUSTOM_SCHEMA:
            values.append(CUSTOM_SCHEMA)
        self.schema_selector.configure(values=values)
        self.selected_schema.set(self._current_schema)

    def _schema_is_dirty(self) -> bool:
        return self._current_schema == CUSTOM_SCHEMA and (
            self.schema_path is None
            or not _same_schema(self.editor.schema, self._saved_schema)
        )

    def _update_editor_labels(self, _event: tk.Event | None = None) -> None:
        if self.editor.show_schema:
            editable = self._current_schema == CUSTOM_SCHEMA
            mode = "editable" if editable else "read-only"
            self.editor.notebook.tab(self.editor._schema_tab, text=f"Schema ({mode})")
        self.editor.notebook.tab(0, text="Document data")
        if (
            self.editor.show_schema
            and self.editor.notebook.select() == str(self.editor._schema_tab)
        ):
            mode = "editable" if self._current_schema == CUSTOM_SCHEMA else "read-only"
            target = f"SCHEMA definition ({mode})"
        else:
            target = "DOCUMENT data"
        if self._current_schema == CUSTOM_SCHEMA:
            name = self.schema_path.name if self.schema_path else "Untitled schema"
            marker = " *" if self._schema_is_dirty() else ""
            target += f"  |  Schema: {name}{marker}"
        self.active_editor.set(f"Active editor: {target}")

    def _confirm_schema_changes(self) -> bool:
        if not self._schema_is_dirty():
            return True
        answer = messagebox.askyesnocancel(
            "Unsaved schema",
            "Save changes to the custom schema?",
            parent=self.root,
        )
        if answer is None:
            return False
        return self.save_schema() if answer else True

    def _use_custom_schema(self, schema: Mapping[str, Any], path: Path | None) -> None:
        self.editor.set_schema(schema)
        self.editor.schema_readonly = False
        self.editor.show_schema = True
        self.schema_path = path
        self._saved_schema = copy.deepcopy(self.editor.schema) if path else None
        self._current_schema = CUSTOM_SCHEMA
        self._update_schema_choices()
        self.editor.notebook.select(self.editor._schema_tab)
        self._update_editor_labels()

    def new_schema(self) -> None:
        if self._confirm_schema_changes():
            self._use_custom_schema({}, None)

    def open_schema(self) -> None:
        filename = filedialog.askopenfilename(
            title="Open schema",
            filetypes=[
                ("JSON and YAML schemas", "*.json *.yaml *.yml"),
                ("All files", "*.*"),
            ],
        )
        if not filename or not self._confirm_schema_changes():
            return
        path = Path(filename)
        try:
            document_format = "json" if path.suffix.lower() == ".json" else "yaml"
            schema = load_document(path.read_text(encoding="utf-8"), document_format)
            if not isinstance(schema, Mapping):
                raise ValueError("The schema root must be an object.")
            validate_schema(schema)
            validate_data(schema, self.editor.data)
        except (OSError, UnicodeError, ValueError, TypeError, YAMLError, SchemaError, Unresolvable) as error:
            messagebox.showerror("Open schema failed", str(error), parent=self.root)
            return
        self._use_custom_schema(schema, path)

    def save_schema(self) -> bool:
        if self._current_schema != CUSTOM_SCHEMA or self.schema_path is None:
            return self.save_schema_as()
        return self._save_schema_to(self.schema_path)

    def save_schema_as(self) -> bool:
        if self.editor.schema is None:
            messagebox.showerror("Save schema failed", "There is no schema to save.", parent=self.root)
            return False
        filename = filedialog.asksaveasfilename(
            title="Save schema",
            defaultextension=".json",
            filetypes=[
                ("JSON schema", "*.json"),
                ("YAML schema", "*.yaml"),
                ("All files", "*.*"),
            ],
        )
        return self._save_schema_to(Path(filename)) if filename else False

    def _save_schema_to(self, path: Path) -> bool:
        schema = self.editor.schema
        if schema is None:
            messagebox.showerror("Save schema failed", "There is no schema to save.", parent=self.root)
            return False
        try:
            if self.path is not None and path.resolve() == self.path.resolve():
                raise ValueError("The schema cannot overwrite the open document.")
            document_format = "json" if path.suffix.lower() == ".json" else "yaml"
            contents = dump_document(schema, document_format)
            path.write_text(contents, encoding="utf-8")
        except (OSError, UnicodeError, ValueError, TypeError, YAMLError) as error:
            messagebox.showerror("Save schema failed", str(error), parent=self.root)
            return False
        if self._current_schema == CUSTOM_SCHEMA:
            self.schema_path = path
            self._saved_schema = copy.deepcopy(schema)
            self._update_editor_labels()
        else:
            self._use_custom_schema(schema, path)
        return True

    def close(self) -> None:
        if self._confirm_schema_changes():
            self.root.destroy()

    def _save_active(self) -> None:
        if (
            self.editor.show_schema
            and self.editor.notebook.select() == str(self.editor._schema_tab)
        ):
            self.save_schema()
        else:
            self.save_file()

    def new_file(self) -> None:
        self.path = None
        self.editor.loads("{}", document_format="yaml")
        self._set_title()

    def open_file(self) -> None:
        filename = filedialog.askopenfilename(
            filetypes=[
                ("JSON and YAML files", "*.json *.yaml *.yml"),
                ("All files", "*.*"),
            ]
        )
        if not filename:
            return
        path = Path(filename)
        try:
            contents = path.read_text(encoding="utf-8")
            document_format = "json" if path.suffix.lower() == ".json" else "yaml"
            if contents.strip():
                self.editor.loads(contents, document_format=document_format)
            else:
                self.editor.load({}, document_format=document_format)
        except (OSError, ValueError) as error:
            messagebox.showerror("Open failed", str(error), parent=self.root)
            return
        self.path = path
        self._set_title()

    def save_file(self) -> None:
        if self.path is None:
            self.save_file_as()
            return
        self._save_to(self.path)

    def save_file_as(self) -> None:
        filename = filedialog.asksaveasfilename(
            defaultextension=".yaml",
            filetypes=[
                ("YAML files", "*.yaml"),
                ("JSON files", "*.json"),
                ("All files", "*.*"),
            ],
        )
        if filename:
            self._save_to(Path(filename))

    def _save_to(self, path: Path) -> None:
        document_format = "json" if path.suffix.lower() == ".json" else "yaml"
        try:
            if self.schema_path is not None and path.resolve() == self.schema_path.resolve():
                raise ValueError("The document cannot overwrite the open schema.")
            path.write_text(
                self.editor.dumps(document_format=document_format),
                encoding="utf-8",
            )
        except (OSError, ValueError) as error:
            messagebox.showerror("Save failed", str(error), parent=self.root)
            return
        self.path = path
        self._set_title()


def main() -> None:
    root = tk.Tk()
    YamlStudioApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
