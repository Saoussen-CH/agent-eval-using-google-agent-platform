# Publishing the codelab

## Prerequisites

- `claat` (`go install github.com/googlecodelabs/tools/claat@latest`, then `export PATH=$PATH:$(go env GOPATH)/bin`)
- Python 3

## Regenerate and export

The codelab's code comes from `solution/`, and its expected outputs from `outputs/`. After any change to `solution/` or `codelab_template.md`, run:

```bash
bash codelab/export.sh
```

It runs `scripts/build_starter.py` (`solution/` → `starter/`), `scripts/build_codelab.py` (`codelab_template.md` → `index.lab.md`), `claat export index.lab.md`, injects the "About this codelab" card and copy buttons, and copies the site to `docs/`.

> Run `claat export index.lab.md` from inside `codelab/`. With a path from another directory, claat treats the argument as a Google Drive file ID and fails with a 404.

## Preview

Open `codelab/agent-eval-using-google-agent-platform/index.html` in a browser, or run `cd codelab && claat serve` and open `http://localhost:9090/agent-eval-using-google-agent-platform/`.

## Publish

1. Push the workspace to `https://github.com/Saoussen-CH/agent-eval-using-google-agent-platform`, the repository the codelab clones in **Set Up Your Environment**. Don't push a `.env`.
2. Serve GitHub Pages from the `docs/` folder.
3. Change `status: Draft` to `status: Published` in `codelab_template.md`.
