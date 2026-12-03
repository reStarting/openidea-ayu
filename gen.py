#!/usr/bin/env python3
"""Build the OpenIDEA ayu theme from the vendored VS Code ayu files.

    python3 -I gen.py

Builds every theme plugin.toml contributes: themes/ayu-<variant>.{theme,scheme}.json,
the control table .scratch/openidea-ayu/对照表-ayu-<variant>.md, and the shareable
package dist/<id>-<version>.zip. Re-reads them and asserts that the files, the table
and mappings.json agree, and that the zip holds exactly the manifest's files plus
the licence and the readme.

A mapping spec in mappings.json:
    c:<key>        ayu colors[key]                       一致
    t:<scope>      foreground of the tokenColors rule     一致
    s:<token>      semanticTokenColors[token]             一致
    r:<spec>       the same, but chosen by surface role   推导
    p:accent       the accent (button.background)         推导
    v:<css>        alias or fixed CSS value               推导
    null           no ayu source: keep the built-in base  缺口
    @xx suffix     the same colour with alpha 0xxx
"""
import json
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent
TABLE = ROOT / ".scratch" / "openidea-ayu" / f"对照表-ayu-{{}}.md"
# Everything the theme validator accepts that this plugin emits.
VALUE = re.compile(
    r"(#[0-9a-fA-F]{3,8}|var\(--[a-z0-9-]+\)|inherit|transparent|italic|normal|none"
    r"|underline wavy #[0-9a-fA-F]{6})"
)
PARTS = (  # file part, mapping sections, template with the 272 tokens
    ("theme", "ui", "ui_extra", "openidea-template.theme.json"),
    ("scheme", "scheme", "scheme_extra", "openidea-template.scheme.json"),
)


def template(name):
    """[(group, token)] in file order; groups come from the template's // comments."""
    rows, group = [], ""
    for line in (ROOT / "source" / name).read_text().splitlines():
        comment = re.match(r"\s*//\s*(.+)$", line)
        if comment:
            group = comment.group(1).strip()
        token = re.match(r'\s*"(--[a-z0-9-]+)"', line)
        if token:
            rows.append((group, token.group(1)))
    return rows


def resolver(ayu):
    used = set()

    def resolve(spec):
        derived = spec.startswith("r:")
        kind, _, arg = spec.removeprefix("r:").partition(":")
        key, _, alpha = arg.partition("@")
        if kind == "c":  # a|b: the first key this variant's file has
            key = next(k for k in key.split("|") if k in ayu["colors"])
            css = ayu["colors"][key]
            used.add(key)
        elif kind == "t":  # the first rule listing exactly this selector
            css = next(r for r in ayu["tokenColors"] if key in " ".join(r["scope"]).split())["settings"]["foreground"]
        elif kind == "s":
            css = ayu["semanticTokenColors"][key]
            css = css["foreground"] if isinstance(css, dict) else css
        elif kind == "p":
            assert key == "accent", spec
            css = ayu["colors"]["button.background"]
        elif kind == "v":
            assert not alpha, spec
            # a value may embed per-variant colours: c:/t:/s: lookups resolve inline
            css = re.sub(r"[cts]:[\w.|@-]+", lambda m: resolve(m.group(0))[0], arg)
            return css, derived
        else:
            raise ValueError(spec)
        assert len(css) in (7, 9) or not alpha, spec
        return css[:7] + alpha if alpha else css, derived

    resolve.used = used
    return resolve


def source(spec):
    kind, _, arg = spec.removeprefix("r:").partition(":")
    return {"c": f"colors.{arg.partition('@')[0]}", "t": f"tokenColors “{arg}”",
            "s": f"semanticTokenColors.{arg}", "p": "ayu accent (= colors.button.background)",
            "v": "别名 / 固定值"}[kind]


def main(variant):
    ayu = json.loads((ROOT / "source" / f"ayu-{variant}.json").read_text())
    mappings = json.loads((ROOT / "mappings.json").read_text())
    resolve = resolver(ayu)
    name = f"Ayu {variant.replace('-', ' ').title()}"
    style = "无边框" if "unbordered" in variant else "带边框"
    heads = {"theme": {"id": f"ayu-{variant}", "name": name, "kind": ayu["type"]},
             "scheme": {"name": name}}
    verdict = lambda spec: "缺口" if spec is None else "推导" if resolve(spec)[1] else "一致"

    rows, written = [], {}
    (ROOT / "themes").mkdir(exist_ok=True)
    for part, base, extra, tpl in PARTS:
        specs = {**mappings[base], **mappings[extra]}
        canonical = template(tpl)
        assert {t for _, t in canonical} == set(mappings[base]), f"{base} must map every template token once"
        rows += [(group, token, specs[token], part) for group, token in canonical]
        rows += [("派生 token（非 272）", token, specs[token], part) for token in mappings[extra]]
        tokens = {token: resolve(spec)[0] for _, token, spec, p in rows if p == part and spec is not None}
        path = ROOT / "themes" / f"ayu-{variant}.{part}.json"
        path.write_text(json.dumps({**heads[part], "tokens": tokens}, indent=2) + "\n")
        written[part] = (path, tokens)

    # Self-check: the files on disk say exactly what the table says.
    for part, (path, tokens) in written.items():
        loaded = json.loads(path.read_text())["tokens"]
        assert loaded == tokens, path
        assert all(len(v) <= 256 and VALUE.fullmatch(v) for v in loaded.values()), path

    unused = [k for k in ayu["colors"] if k not in resolve.used]
    tally = {v: sum(verdict(s) == v for _, _, s, _ in rows) for v in ("一致", "推导", "缺口")}
    lines = [f"# Ayu {variant.title()} → OpenIDEA 对照表（由 gen.py 生成，勿手改）", "",
             f"来源：source/ayu-{variant}.json（teabyii/ayu 1.6.0，{style}变体）。"
             f"共 {len(rows)} 行：一致 {tally['一致']}、推导 {tally['推导']}、缺口 {tally['缺口']}。", "",
             "- 一致：直接取 VS Code ayu 里同角色的值。",
             "- 推导：VS Code 没有对应键，按表面角色取 ayu 的键或调色板，需人工复核。",
             f"- 缺口：没有 ayu 出处，不写入，保留内置基色（{heads['theme']['kind']}）。", ""]
    last = None
    for group, token, spec, _ in rows:
        if group != last:
            lines += ["", f"## {group}", "", "| token | 来源 | 生成值 | 判定 |", "|---|---|---|---|"]
            last = group
        value = "—" if spec is None else resolve(spec)[0]
        lines.append(f"| `{token}` | {source(spec) if spec else '—'} | {value} | {verdict(spec)} |")
    lines += ["", "## 没有用到的 VS Code 键", "",
              f"共 {len(unused)} 个：OpenIDEA 没有对应 token，或被同组其他键代表。", "",
              "<details><summary>展开</summary>", "", " ".join(unused), "", "</details>", ""]
    TABLE.parent.mkdir(exist_ok=True, parents=True)
    table = TABLE.with_name(TABLE.name.format(variant))
    table.write_text("\n".join(lines))
    print(f"{name}: 一致 {tally['一致']} / 推导 {tally['推导']} / 缺口 {tally['缺口']}；"
          f"未用 VS Code 键 {len(unused)}")
    print(f"  {written['theme'][0]}\n  {written['scheme'][0]}\n  {table}")


def manifest():
    """(id, version, contributed files) — read by regex: Python 3.10 has no tomllib."""
    text = (ROOT / "plugin.toml").read_text()
    field = lambda key: re.search(rf'^{key} = "(.+)"$', text, re.M).group(1)
    files = re.findall(r'^(?:path|editor-scheme) = "(.+)"$', text, re.M)
    icon = re.search(r'^icon = "(.+)"$', text, re.M)  # top-level only: a match inside a table is wrong
    return field("id"), field("version"), [*files, *(icon and (icon.group(1),) or ())]


def pack(name, files):
    """dist/<name>: the manifest, its files and the licence/readme — nothing else."""
    members = ["plugin.toml", *files, *(f for f in ("LICENSE", "README.md") if (ROOT / f).exists())]
    out = ROOT / "dist" / name
    out.parent.mkdir(exist_ok=True)
    for stale in out.parent.glob("*.zip"):  # a bumped version leaves the old package behind
        stale.unlink()
    with ZipFile(out, "w", ZIP_DEFLATED) as zip:
        for member in members:
            zip.write(ROOT / member, member)
    with ZipFile(out) as zip:  # what recipients get is exactly the allowlist
        assert sorted(zip.namelist()) == sorted(members) and zip.testzip() is None, out
    print(f"  {out}")


if __name__ == "__main__":
    plugin_id, version, files = manifest()
    variants = {Path(f).name.split(".")[0].removeprefix("ayu-") for f in files if f.endswith(".theme.json")}
    for variant in sorted(variants):
        main(variant)
    pack(f"{plugin_id}-{version}.zip", files)
