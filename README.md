# YAMLStudio

YAMLStudio is a desktop JSON and YAML editor built with
[`tkjsonyaml`](https://github.com/fangface-hub/tkjsonyaml). It includes
selectable Docker Compose, Kubernetes, and GitHub Actions workflow schemas.

## Requirements

- Python 3.12 or later and Tkinter
- [uv](https://docs.astral.sh/uv/) for development and builds
- On Linux, install the operating system's Tkinter package (for example,
  `sudo apt-get install python3-tk` on Ubuntu)

## Run and test

```shell
uv sync --group dev
uv run yaml-studio
uv run pytest -q
```

Use **Document → Open** and **Document → Save** to work with `.json`, `.yaml`, and
`.yml` files. By default, no schema is selected, so JSON and YAML documents can
be edited without schema constraints. Choose a schema from the selector above
the editor to validate the document against it. Built-in schemas are displayed
in a read-only Schema tab; choose **None (no validation)** to remove the
constraint and hide the tab. Switching schemas does not change the document.
The editor supports one YAML document at a time.

Use **Schema → New schema** to create an editable schema, or **Schema → Open
schema** to load a JSON or YAML schema file. Use **Schema → Save schema** or
**Save schema as** to save it separately from the document. Saving a built-in
schema creates an editable copy; the bundled schema remains unchanged. The
schema root must be an object. The active-editor label and tab names distinguish
document data from an editable or read-only schema. An asterisk marks an
unsaved custom schema. Before switching schemas or exiting, you can save or
discard changes, or cancel the operation. Document menu commands and Ctrl+S
in the Document data tab save the document; Ctrl+S in the Schema tab saves
the schema. The Document and Schema menu commands always operate on their
respective files.

The bundled schema catalog includes the current Compose Specification,
Kubernetes resource envelopes for versions 1.32, 1.33, and 1.34, and a
GitHub Actions workflow schema. Kubernetes entries validate the common
`apiVersion`, `kind`, and `metadata` resource shape rather than the complete
version-specific Kubernetes API. The Compose and workflow schemas cover
common fields and allow extension fields. Full upstream schema coverage and
automatic schema-version conversion are future enhancements; choosing a
schema validates the document but does not migrate it.

To build a Compose document, select the Compose schema, select the root and
add the `services` key, then
select `services` and add a service such as `web`. The editor creates object
and array values through its add controls, so you do not need to enter `{}` or
`[]` manually. Select the service to add fields such as `image`. Empty
`services` is allowed while editing but remains a validation error.

## Windows and Microsoft Store packaging

Build a standalone Windows application and an unsigned MSIX package on a
Windows machine with the Windows SDK (`makeappx.exe`) installed:

```powershell
./build_nuitka.ps1
./build_msix.ps1 -Publisher "CN=<publisher ID>" `
  -IdentityName "<Store package identity>" `
  -PublisherDisplayName "<publisher>"
```

The package identity and publisher must match the values assigned in
Microsoft Partner Center before Store submission. The MSIX workflow can be
started manually from GitHub Actions and uploads the unsigned package as an
artifact; Microsoft Store signs packages submitted for publication.

## License

YAMLStudio is licensed under the MIT License. Its runtime editor widget and
the JSON/YAML, Tkinter, and tree-view components are installed as dependencies
from the corresponding `fangface-hub` packages.
