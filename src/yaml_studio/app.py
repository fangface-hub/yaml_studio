"""Tkinter entry point for YAMLStudio."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from tkjsonyaml import JsonYamlEditor

from yaml_studio.schemas import SCHEMAS, SchemaDefinition


class YamlStudioApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.path: Path | None = None
        self.selected_schema = tk.StringVar(value=str(SCHEMAS[0]))
        self.root.title("YAMLStudio")
        self.root.geometry("1100x720")
        self._create_menu()

        schema_bar = ttk.Frame(root, padding=(8, 6))
        schema_bar.pack(fill="x")
        ttk.Label(schema_bar, text="Schema:").pack(side="left")
        self.schema_selector = ttk.Combobox(
            schema_bar,
            textvariable=self.selected_schema,
            values=[str(schema) for schema in SCHEMAS],
            state="readonly",
            width=42,
        )
        self.schema_selector.pack(side="left", padx=(6, 0))
        self.schema_selector.bind("<<ComboboxSelected>>", self._select_schema)

        self.editor = JsonYamlEditor(
            root,
            document_format="yaml",
            schema=SCHEMAS[0].load(),
            schema_readonly=True,
            show_schema=True,
            yaml_options={"indent": {"mapping": 2, "sequence": 4, "offset": 2}},
        )
        self.editor.pack(fill="both", expand=True)
        self._set_title()

    def _create_menu(self) -> None:
        menu = tk.Menu(self.root)
        file_menu = tk.Menu(menu, tearoff=False)
        file_menu.add_command(label="New", command=self.new_file, accelerator="Ctrl+N")
        file_menu.add_command(label="Open…", command=self.open_file, accelerator="Ctrl+O")
        file_menu.add_command(label="Save", command=self.save_file, accelerator="Ctrl+S")
        file_menu.add_command(label="Save As…", command=self.save_file_as)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.destroy)
        menu.add_cascade(label="File", menu=file_menu)
        self.root.configure(menu=menu)
        self.root.bind("<Control-n>", lambda _event: self.new_file())
        self.root.bind("<Control-o>", lambda _event: self.open_file())
        self.root.bind("<Control-s>", lambda _event: self.save_file())

    def _set_title(self) -> None:
        filename = self.path.name if self.path else "Untitled"
        self.root.title(f"{filename} — YAMLStudio")

    def _select_schema(self, _event: tk.Event | None = None) -> None:
        selected = self.selected_schema.get()
        schema = next((item for item in SCHEMAS if str(item) == selected), None)
        if schema is not None:
            self.editor.set_schema(schema.load())

    def new_file(self) -> None:
        self.path = None
        self.editor.loads("", document_format="yaml")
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
            self.editor.loads(contents, document_format=document_format)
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
