"""Offline inventory report. All file names are escaped before rendering."""
from html import escape
from pathlib import Path


def category(name):
    ext = Path(name).suffix.lower()
    for label, suffixes in (
        ("Simulation", ".mph .slx .sim .inp .odb"),
        ("Data", ".mat .csv .parquet .h5 .npy .npz .xlsx .hdf5"),
        ("Model", ".pt .pth .ckpt .safetensors .onnx"),
        ("Code", ".py .m .ipynb .r .cpp .jl"),
        ("Paper", ".tex .bib .pdf .docx .md"),
        ("Archive", ".zip .rar .gz .7z"),
    ):
        if ext in suffixes.split():
            return label
    return "Other"


def render(data):
    total = data["logical_bytes"]
    sizes = {}
    for item in data["files"]:
        label = category(item["path"])
        sizes[label] = sizes.get(label, 0) + item["bytes"]
    parts = ['''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Mnemosyne | Research inventory</title>
<style>
body{margin:5vh auto;max-width:900px;padding:0 5%;background:#f4f6fa;color:#162d42;font:16px/1.6 system-ui}
main,header{padding:5%;background:white;border-radius:18px;margin:18px 0;overflow-wrap:anywhere}
header{background:#102d41;color:white}small{color:#76e4cc;letter-spacing:3px}
h1{font-size:clamp(24px,5vw,44px);margin:12px 0}progress{accent-color:#088577;width:100%}
summary{cursor:pointer;font-weight:bold}details{padding:12px 0;border-top:1px solid #dde5ec}
li{padding:4px}b{color:#076957}</style>
<header><small>MNEMOSYNE / 1.0</small><h1>Research inventory</h1>''',
             f'{data["count"]:,} files · {total:,} logical bytes · {len(data["skipped"])} skipped entries</header>',
             '<main><h2>Storage by file type</h2>']
    for name, size in sorted(sizes.items(), key=lambda pair: -pair[1]):
        parts.append(f'{name} · {size:,} bytes<progress max="{max(total,1)}" value="{size}"></progress>')
    parts.append('<p>Extensions suggest roles only. Hard links count once per path.</p>'
                 '<details open><summary>Largest files · up to 50</summary><ol>')
    for item in data["files"][:50]:
        parts.append(f'<li><b>{item["bytes"]:,} B</b> · {escape(item["path"])}</li>')
    parts.append('</ol></details><h2>Matching content</h2>')
    if data["duplicates"] is None:
        parts.append('Hashing disabled. Run with --duplicates to compare files.')
    elif not data["duplicates"]:
        parts.append('No matches among compared files.')
    for group in data["duplicates"] or []:
        parts.append(f'<details><summary>{len(group["paths"])} paths · {group["file_ids"]} file IDs'
                     f' · {group["bytes_each"]:,} B each</summary>')
        parts.extend('<div>'+escape(p)+'</div>' for p in group["paths"])
        parts.append('</details>')
    parts.append('<p>Check dependencies and backup roles before taking action.</p>'
                 '<details><summary>Skipped entries</summary>')
    parts.extend('<div>'+escape(p)+'</div>' for p in data["skipped"])
    parts.append('</details></main></html>')
    return '\n'.join(parts)
