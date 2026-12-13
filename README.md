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

Use **File → Open** and **File → Save** to work with `.json`, `.yaml`, and
`.yml` files. Choose a schema from the selector above the editor; the selected
schema is used for document validation. The editor supports one YAML document
at a time.

The bundled schema catalog includes the current Compose Specification,
Kubernetes resource envelopes for versions 1.32, 1.33, and 1.34, and a
GitHub Actions workflow schema. Kubernetes entries validate the common
`apiVersion`, `kind`, and `metadata` resource shape rather than the complete
version-specific Kubernetes API. The Compose and workflow schemas cover
common fields and allow extension fields. Full upstream schema coverage and
automatic schema-version conversion are future enhancements; choosing a
schema validates the document but does not migrate it.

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
