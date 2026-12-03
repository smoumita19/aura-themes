# Theme development

## Recommended repo structure (target)

```
aura-themes/
├── AGENTS.md                      # product + agent entry
├── docs/
│   └── THEME_DEV.md               # this file
├── .cursor/
│   ├── rules/
│   │   ├── project-audit.mdc      # architecture audits
│   │   └── theme-workflow.mdc     # author → test pipeline
│   └── skills/
│       ├── theme-author/          # implement a style
│       └── theme-tester/          # validate a style
├── aurathemes/                  # runtime package
│   ├── styles/                    # one module per theme
│   │   ├── __init__.py            # STYLES registry + render_art()
│   │   ├── common.py              # shared hearts, gradients, folder outlines
│   │   ├── hybrid.py
│   │   ├── pixel.py
│   │   ├── glass.py
│   │   ├── neon.py
│   │   └── cars.py
│   ├── assets/
│   │   ├── characters/            # hybrid sprites
│   │   └── pixel/                 # punched Retro Girly PNGs
│   ├── cli.py / core.py / …
│   └── __init__.py                # ART_VERSION
├── references/                    # compare-*.jpg inputs
├── previews/                      # generated sheets (gitignored OK)
├── tests/
│   └── test_styles.py             # distinctness + ICO + registry
└── tools/
    ├── compare_styles.py
    └── prepare_*.py
```

New themes land as `styles/{id}.py` and register in `styles/__init__.py`.

## Agent workflow

| Phase | Agent / skill | Does |
|-------|----------------|------|
| 0 General fixes | **implementer** | Bugs, CLI, Rainmeter, non-theme features |
| 1 Design + code | **theme-author** | Add renderer, register, bump `ART_VERSION`, preview |
| 2 Verify | **theme-tester** | pytest + compare PNGs + optional live apply |
| 3 Ship | human / apply | `python -m aurathemes themes {id}` |

Do not skip tester. Author must not mark a theme done without a pass.

### What this pattern is called

In Cursor this is **project rules + agent skills** (specialized playbooks for one Agent).

In the wider industry you’ll see the same idea as:

- **Specialist / role agents** — author, tester, reviewer
- **Multi-agent workflow** — handoff between roles (author → tester)
- **Agentic SDLC** — plan → implement → verify, with agents owning steps

You are not running four separate products; you are giving **one coding agent** different **playbooks** so “fix the bug” vs “make a theme” vs “audit” stay consistent.

## Checklist for a new style id

- [ ] `render(name, theme, frame, kind)` for `character` / `folder` / `app`
- [ ] Registered in `STYLES` + `STYLE_INFO` + `RENDERERS`
- [ ] Visually ≠ hybrid, pixel, glass, neon (especially glass vs neon)
- [ ] `pytest tests/test_styles.py` green
- [ ] `previews/{id}.png` generated
- [ ] `ART_VERSION` bumped
