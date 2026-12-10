# Agent Evaluation Using Google Agent Platform: Evaluate and Improve a Multi-Agent ADK Agent

Run the **Quality Flywheel** of agent evaluation in Google Agent Platform end to end from Cloud Shell on a multi-agent ADK restaurant booking agent: define what the agent must pass, prepare data, generate traces, grade, analyze failures, optimize and iterate, then ship and monitor.

| Path | What it is |
|---|---|
| `starter/` | The project participants start from: a `uv` project with nine numbered `# TODO`s. Generated from `solution/` |
| `solution/` | The complete, tested project |
| `codelab/index.lab.md` | The codelab source (claat markdown). Generated |
| `codelab/codelab_template.md` | The codelab text: edit this one |
| `codelab/outputs/` | The terminal outputs of a real run, shown in the codelab |
| `codelab/scripts/` | `build_starter.py` (solution → starter) and `build_codelab.py` (template → index.lab.md) |
| `codelab/export.sh` | Regenerates everything, exports the codelab to HTML with `claat`, and copies the site to `docs/` |
| `codelab/diagrams/` | Images used by the codelab |
| `docs/` | The exported site, ready for GitHub Pages |
| `notebook/` | The earlier notebook version of this work. The codelab doesn't use it |

## Update the codelab

Edit `solution/` or `codelab/codelab_template.md`, then run:

```bash
bash codelab/export.sh
```

See `codelab/PUBLISH.md` for previewing and publishing.
