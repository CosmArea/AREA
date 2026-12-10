# Writing documentation

The documentation is a [Zensical](https://zensical.org/) site, configured in `mkdocs.yml` at the root of
the repository. Pages are Markdown files in `docs/`, and the tooling lives in `tools/docs/`.

## Preview the site locally

Zensical needs Python 3.10 or newer. From the root of the repository:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r tools/docs/requirements.txt
PYTHONPATH=tools/docs zensical serve
```

The site is served on <http://localhost:8000> and reloads when a file changes.

!!! note
    `PYTHONPATH=tools/docs` is required: it lets the build load the `.awkfl` diagram generator. Without
    it, the build stops with `cannot find module 'awkfl_mermaid'`.

## Add a page

1. Create a Markdown file in `docs/`, starting with a `# Title`.
2. Add it to the `nav` section of `mkdocs.yml`.
3. Link other pages with relative paths to their `.md` file, e.g. `[Workflows](../workflows/index.md)`.

## Diagrams

Write diagrams in [Mermaid](https://mermaid.js.org/), in a `mermaid` code block:

````markdown
```mermaid
flowchart LR
    trigger(("GitHub issue")) --> notify("Discord message")
```
````

GitHub also renders these blocks, so diagrams can be reviewed in pull requests.

### Workflow diagrams from `.awkfl` files

A workflow diagram can be generated from an [`.awkfl`](../workflows/awkfl-specification.md) file instead of
being drawn by hand. Put the file in `docs/examples/` and include it in an `awkfl` code block:

````markdown
```awkfl
;--8<-- "examples/notify-on-status.awkfl"
```
````

The block is replaced by a Mermaid diagram when the site is built. The same file can also be shown as
code by including it in a `json` block. If the workflow does not follow the specification, the build
fails and lists the errors.

The generator also works from the command line:

```bash
# Print the Mermaid source of a workflow
python3 tools/docs/awkfl_mermaid.py docs/examples/notify-on-status.awkfl

# Only check that workflows follow the specification
python3 tools/docs/awkfl_mermaid.py --check docs/examples/*.awkfl
```

## Publication

The `docs` job of the CI workflow runs on every pull request that changes the documentation: it tests
the generator, checks the example workflows and builds the site in strict mode, so a broken link or an
invalid workflow blocks the pull request. Once merged into `main`, the `Documentation` workflow publishes
the site to GitHub Pages.
