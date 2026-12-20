# Caught Red-Handed: The Guilty Cat

[![make.fun · u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d](https://make.fun/badge/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d.svg)](https://make.fun/bounty/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d?utm_source=github&utm_medium=readme&utm_campaign=u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d)
[![rank](https://make.fun/badge/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d/heruruben-hub/guilty-cat-caught-20261220/rank.svg)](https://make.fun/bounty/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d)
[![reward](https://make.fun/badge/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d/heruruben-hub/guilty-cat-caught-20261220/reward.svg)](https://make.fun/bounty/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d?utm_source=github&utm_medium=readme&utm_campaign=u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d)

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
