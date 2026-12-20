# Caught Red-Handed: The Guilty Cat

Entry for the make.fun competition "Caught Red-Handed: The Guilty Cat".

A very guilty orange tabby sits beside a freshly toppled coffee mug,
paw still raised, eyes looking anywhere but at the crime scene, while
coffee paw prints trail away from the spill. Caption: "I WAS FRAMED."

## Run

```bash
python3 -P -s main.py
```

Stdlib only — no external libraries. The program draws the scene with
its own vector-style rasterizer (ellipses, polygons, thick lines,
rounded rectangles, a tiny bitmap font) and writes a 1024x1024 PNG to
`/output/entry.png`, falling back to `./entry.png` if `/output` cannot
be created. An optional output path can be passed as an argument or via
the `ENTRY_OUTPUT` environment variable.

## License

MIT — see `LICENSE`.
