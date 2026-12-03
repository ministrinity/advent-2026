"""Adds days saved from WhatsApp Web (advent-*.json in Downloads) and rebuilds index.html.

Each JSON maps a day number to {text, img (data: URL)}. The text is kept verbatim in days/dec-N.txt;
the page is made only from those files, so a rebuild never changes wording.
Usage: python build.py [saved.json ...]
"""
import base64, html, json, pathlib, sys, datetime

ROOT = pathlib.Path(__file__).parent
DAYS, IMG = ROOT / "days", ROOT / "img"


def add(path):
    for day, d in json.loads(pathlib.Path(path).read_text(encoding="utf-8")).items():
        n = int(day)
        assert 1 <= n <= 25 and d["text"].strip(), f"bad day {day}"
        DAYS.mkdir(exist_ok=True); IMG.mkdir(exist_ok=True)
        (DAYS / f"dec-{n}.txt").write_text(d["text"], encoding="utf-8", newline="\n")
        if d.get("img"):
            (IMG / f"dec-{n}.jpg").write_bytes(base64.b64decode(d["img"].split(",", 1)[1]))
        print(f"dec-{n}: {len(d['text'])} chars, image {'yes' if d.get('img') else 'NO'}")


def article(n):
    text = (DAYS / f"dec-{n}.txt").read_text(encoding="utf-8").strip()
    paras = [p.strip() for p in text.replace("\r", "").split("\n\n") if p.strip()]
    signer = paras[-1].splitlines()[-1].strip()
    # The first paragraph is the title when the author wrote one in capitals ("MY YES TO JESUS").
    title = paras[0] if paras[0].isupper() and len(paras[0]) < 80 else None
    body = paras[1:] if title else paras
    date = datetime.date(2026, 12, n).strftime("%A %-d December") if sys.platform != "win32" \
        else datetime.date(2026, 12, n).strftime("%A %#d December")
    e = html.escape
    out = [f'<article id="dec-{n}">', f"<h4>Advent · {e(date)}</h4>",
           f"<h2>{e(title.title() if title else f'December {n}')}</h2>", f'<p class="by">By {e(signer)}</p>']
    if (IMG / f"dec-{n}.jpg").exists():
        out.append(f'<img src="img/dec-{n}.jpg" alt="December {n}">')
    out += ["<p>" + "<br>".join(e(l) for l in p.splitlines()) + "</p>" for p in body]
    return "\n".join(out + ["</article>"])


def build():
    have = sorted(int(p.stem[4:]) for p in DAYS.glob("dec-*.txt"))
    cal = "".join(f'<a href="#dec-{n}">{n}</a>' if n in have else f"<span>{n}</span>" for n in range(1, 26))
    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>Advent Devotionals 2026</title>
<style>
body{{margin:0;background:#0e1712;color:#e9e6da;font:18px/1.6 Georgia,serif}}
main{{max-width:720px;margin:auto;padding:24px}}
h1{{color:#dcebdd;font-weight:normal}} h4{{color:#e8b25a;font-variant:small-caps;letter-spacing:.08em;margin:0}}
h2{{color:#dcebdd;margin:.2em 0}} .by{{color:#8fa396}}
nav{{display:grid;grid-template-columns:repeat(7,1fr);gap:6px;margin:16px 0 32px}}
nav a,nav span{{text-align:center;padding:8px;border-radius:6px;background:#16221b;color:#e8b25a;text-decoration:none}}
nav span{{color:#31443a}}
article{{background:#16221b;border:1px solid #263a2e;border-radius:12px;padding:24px;margin:0 0 32px}}
img{{width:100%;border-radius:8px}}
</style></head><body><main>
<h1>Advent Devotionals</h1>
<nav>{cal}</nav>
{chr(10).join(article(n) for n in have)}
</main></body></html>
"""
    (ROOT / "index.html").write_text(page, encoding="utf-8", newline="\n")
    print("index.html:", ", ".join(f"dec-{n}" for n in have))


if __name__ == "__main__":
    for p in sys.argv[1:]:
        add(p)
    build()
