"""Adds days saved from WhatsApp Web (advent-*.json in Downloads) and rebuilds index.html.

Each JSON maps a day number to {text, img (data: URL)}. The text is kept verbatim in days/dec-N.txt;
the page is made only from those files, so a rebuild never changes wording.
Usage: python build.py [saved.json ...]
"""
import base64, hashlib, html, json, pathlib, re, subprocess, sys, datetime, urllib.request

ROOT = pathlib.Path(__file__).parent
DAYS, IMG = ROOT / "days", ROOT / "img"
# Forrest Frank's "24 Days of Jesus" series (@hiforrest). The feed only holds the latest 15 uploads, so finds are kept.
FEED = "https://www.youtube.com/feeds/videos.xml?channel_id=UCLtNLP4wxWCVUv8bSgIfNvw"
VIDEOS = ROOT / "videos.txt"
SITE = "https://ministrinity.github.io/advent-2026/"
SHARE = ROOT / "share"   # share/dec-N.html: a day's own link, so a chat shows that day's title and photo


def card(title, url, image):
    """The tags chat apps read for a link's preview."""
    return (f'<meta property="og:title" content="{html.escape(title)}">\n'
            f'<meta property="og:description" content="Advent devotionals from Hillsong Creative, a new one each day.">\n'
            f'<meta property="og:type" content="article">\n<meta property="og:url" content="{url}">\n'
            + (f'<meta property="og:image" content="{image}">\n<meta name="twitter:card" content="summary_large_image">\n' if image else ""))


def img_src(n):
    # The version follows the bytes: a corrected photo gets a new address, so browsers and the TVs fetch it again.
    return f"img/dec-{n}.jpg?v={hashlib.md5((IMG / f'dec-{n}.jpg').read_bytes()).hexdigest()[:8]}"


def photo(n):
    return SITE + img_src(n) if (IMG / f"dec-{n}.jpg").exists() else ""


def share_page(n, title):
    SHARE.mkdir(exist_ok=True)
    (SHARE / f"dec-{n}.html").write_text(
        f'<!doctype html>\n<meta charset="utf-8">\n<meta name="robots" content="noindex,nofollow">\n<title>{html.escape(title)}</title>\n'
        + card(title, f"{SITE}share/dec-{n}.html", photo(n))
        + f'<meta http-equiv="refresh" content="0;url=../#dec-{n}">\n<a href="../#dec-{n}">{html.escape(title)}</a>\n',
        encoding="utf-8", newline="\n")


def series(feed):
    """{day: video id} for the 2026 series' entries in the channel feed."""
    found = {}
    for e in feed.split("<entry>")[1:]:
        vid = re.search(r"<yt:videoId>([\w-]{11})<", e)
        day = re.search(r"<title>24 DAYS OF JESUS \(day (\d+)", e, re.I)
        new = re.search(r"<published>2026-1[12]-", e)
        if vid and day and new and 1 <= int(day[1]) <= 24:
            found.setdefault(int(day[1]), vid[1])
    return found


assert series("<entry><yt:videoId>abcdefghijk</yt:videoId><title>24 DAYS OF JESUS (day 7, Luke 7)</title>"
              "<published>2026-12-07T04:00:00+00:00</published></entry>") == {7: "abcdefghijk"}


def videos():
    have = {int(a): b for a, b in (l.split() for l in VIDEOS.read_text().splitlines())} if VIDEOS.exists() else {}
    try:
        with urllib.request.urlopen(FEED, timeout=20) as r:
            have = {**series(r.read().decode("utf-8")), **have}
    except OSError as x:
        print("videos: feed not read:", x)
    VIDEOS.write_text("".join(f"{n} {v}\n" for n, v in sorted(have.items())), newline="\n")
    return have


def add(path):
    for day, d in json.loads(pathlib.Path(path).read_text(encoding="utf-8")).items():
        n = int(day)
        assert 1 <= n <= 25 and d["text"].strip(), f"bad day {day}"
        DAYS.mkdir(exist_ok=True); IMG.mkdir(exist_ok=True)
        (DAYS / f"dec-{n}.txt").write_text(d["text"], encoding="utf-8", newline="\n")
        if d.get("img"):
            raw = base64.b64decode(d["img"].split(",", 1)[1])
            # Refuse a picture another day already has: a wrong capture once slipped in as a copy of Dec 4.
            for other in IMG.glob("dec-*.jpg"):
                if other.name != f"dec-{n}.jpg" and other.read_bytes() == raw:
                    raise SystemExit(f"dec-{n} image is identical to {other.name}; re-save the photo from WhatsApp")
            (IMG / f"dec-{n}.jpg").write_bytes(raw)
        print(f"dec-{n}: {len(d['text'])} chars, image {'yes' if d.get('img') else 'NO'}")


def byline(name):
    # The TV's card reads this from the raw page, so "Jo & Annie" keeps a plain & (valid HTML before a space).
    return html.escape(name, quote=False).replace("&amp; ", "& ")


assert byline("Jo & Annie") == "Jo & Annie" and byline("<b>") == "&lt;b&gt;"


def article(n, video):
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
           f"<h2>{e(title.title() if title else f'December {n}')}</h2>", f'<p class="by">By {byline(signer)}</p>']
    if video:   # straight to the video from the top of the day (a div: the TV app takes only p, h and img)
        out.append(f'<div class="jump"><a href="https://www.youtube.com/watch?v={video}" data-yt="{video}">'
                   f'<img-v style="background-image:url(https://i.ytimg.com/vi/{video}/mqdefault.jpg)"></img-v>'
                   f'▶ Watch today’s video</a></div>')
    if (IMG / f"dec-{n}.jpg").exists():
        out.append(f'<img src="{img_src(n)}" alt="December {n}">')
    out += ["<p>" + "<br>".join(e(l) for l in p.splitlines()) + "</p>" for p in body]
    if video:   # the TV app reads the id from the class; the thumbnail is CSS so the app doesn't take it for the day's photo
        out.append(f'<p class="video yt-{video}"><a href="https://www.youtube.com/watch?v={video}" data-yt="{video}" '
                   f'style="background-image:url(https://i.ytimg.com/vi/{video}/hqdefault.jpg)">'
                   f'<span>▶ 24 Days of Jesus · Day {n} (Forrest Frank)</span></a></p>')
    heading = title.title() if title else f"December {n}"
    share_page(n, f"{heading} · Advent, by {signer}")
    out.append(f'<div><button class="share" data-url="{SITE}share/dec-{n}.html" data-title="{e(heading)}">Share this day</button></div>')
    return "\n".join(out + ["</article>"])


def build():
    have = sorted(int(p.stem[4:]) for p in DAYS.glob("dec-*.txt"))
    vids = videos()
    cal = "".join(f'<a href="#dec-{n}">{n}</a>' if n in have else f"<span>{n}</span>" for n in range(1, 26))
    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>Advent Devotionals 2026</title>
{card("Advent Devotionals 2026", SITE, photo(have[-1]) if have else "")}<style>
body{{margin:0;background:#0e1712;color:#e9e6da;font:18px/1.6 Georgia,serif}}
main{{max-width:720px;margin:auto;padding:24px}}
h1{{color:#dcebdd;font-weight:normal}} h4{{color:#e8b25a;font-variant:small-caps;letter-spacing:.08em;margin:0}}
h2{{color:#dcebdd;margin:.2em 0}} .by{{color:#8fa396}}
nav{{display:grid;grid-template-columns:repeat(7,1fr);gap:6px;margin:16px 0 32px}}
nav a,nav span{{text-align:center;padding:8px;border-radius:6px;background:#16221b;color:#e8b25a;text-decoration:none}}
nav span{{color:#31443a}}
article{{background:#16221b;border:1px solid #263a2e;border-radius:12px;padding:24px;margin:0 0 32px}}
img{{width:100%;border-radius:8px}}
.video a{{display:flex;align-items:flex-end;aspect-ratio:16/9;border-radius:8px;background-size:cover;background-position:center;text-decoration:none}}
.video span{{background:#000b;color:#e8b25a;padding:10px 14px;width:100%;border-radius:0 0 8px 8px}}
.jump a{{display:flex;align-items:center;gap:14px;background:#1f2f25;border:1px solid #e8b25a;border-radius:10px;padding:10px;margin:0 0 18px;color:#e8b25a;text-decoration:none}}
.jump img-v{{width:120px;aspect-ratio:16/9;border-radius:6px;background-size:cover;background-position:center}}
.share{{background:#1f2f25;color:#e8b25a;border:1px solid #e8b25a;border-radius:10px;padding:10px 18px;font:inherit;cursor:pointer}}
#player{{position:fixed;inset:0;background:#000;display:flex;flex-direction:column}} #player iframe{{flex:1;border:0}}
#player button{{background:#16221b;color:#e8b25a;border:0;padding:14px;font:inherit}}
</style></head><body><main>
<h1>Advent Devotionals</h1>
<button class="share" data-url="{SITE}" data-title="Advent Devotionals 2026">Share this page</button>
<nav>{cal}</nav>
{chr(10).join(article(n, vids.get(n)) for n in have)}
</main><script>
document.addEventListener('click',function(e){{var s=e.target.closest('button.share');if(!s)return;var u=s.dataset.url;
if(navigator.share)navigator.share({{title:s.dataset.title,url:u}}).catch(function(){{}});
else navigator.clipboard.writeText(u).then(function(){{s.textContent='Link copied';}},function(){{prompt('Copy this link',u);}});}});
document.addEventListener('click',function(e){{var a=e.target.closest('a[data-yt]');if(!a)return;e.preventDefault();
var p=document.createElement('div');p.id='player';p.innerHTML='<button>✕ Close</button><iframe allow="autoplay; fullscreen; encrypted-media" allowfullscreen src="https://www.youtube.com/embed/'+a.dataset.yt+'?autoplay=1"></iframe>';
p.firstChild.onclick=function(){{p.remove();if(document.fullscreenElement)document.exitFullscreen();}};
document.body.appendChild(p);if(p.requestFullscreen)p.requestFullscreen().catch(function(){{}});}});
</script></body></html>
"""
    (ROOT / "index.html").write_text(page, encoding="utf-8", newline="\n")
    print("index.html:", ", ".join(f"dec-{n}" for n in have))


def publish(message):
    def git(*a):
        return subprocess.run(["git", "-C", str(ROOT), *a], check=True, capture_output=True, text=True).stdout
    git("add", "index.html", "videos.txt", "share", *(p for p in ("days", "img") if (ROOT / p).exists()))
    if git("diff", "--cached", "--name-only").strip():
        git("commit", "-m", message)
        git("push")
        print("published")


def logged(name):
    f = ROOT / name
    return {int(m[1]) for m in re.finditer(r"^dec-(\d+)", f.read_text() if f.exists() else "", re.M)}


def todo(today, forwarded, missed, on_page):
    """What a run still has to do on December `today`; empty means nothing."""
    jobs = [f"today: dec-{today} is not forwarded"] if today not in forwarded else []
    jobs += [f"missed day: dec-{m}" for m in range(4, today) if m not in forwarded | missed][:1]
    jobs += [f"page: dec-{m} was forwarded but is not on the page" for m in sorted(forwarded - on_page)]
    return jobs


assert todo(5, {1, 2, 3, 4, 5}, set(), {1, 2, 3, 4, 5}) == []
assert todo(7, {4, 6}, set(), {4}) == ["today: dec-7 is not forwarded", "missed day: dec-5", "page: dec-6 was forwarded but is not on the page"]


def status():
    now = datetime.datetime.now()
    print("now:", now.strftime("%A %d/%m/%Y %H:%M"))
    if (now.year, now.month) != (2026, 12) or not 4 <= now.day <= 25:
        return print("NOTHING TO DO: outside 4-25 December 2026.")
    jobs = todo(now.day, logged("forwarded.log"), logged("missed.log"), {int(p.stem[4:]) for p in DAYS.glob("dec-*.txt")})
    if not jobs:
        return print("NOTHING TO DO. End the run now with one line.")
    print("\n".join(jobs), "\n\n" + (ROOT / "RUNBOOK.md").read_text(encoding="utf-8"))


def log(name, day, note):
    assert 4 <= day <= 25, day
    with (ROOT / name).open("a", encoding="utf-8") as f:
        f.write(f"dec-{day} {note} {datetime.datetime.now():%d/%m %H:%M}\n")
    print("logged", name, day)


if __name__ == "__main__":
    # The scheduled runs use only --status, --sent N, --notfound N and --day, so one permission rule covers them all.
    args = sys.argv[1:]
    sys.stdout.reconfigure(encoding="utf-8") if sys.stdout else None
    if args[:1] == ["--status"]:
        status()
    elif args[:1] == ["--sent"]:
        log("forwarded.log", int(args[1]), "forwarded")
    elif args[:1] == ["--notfound"]:
        log("missed.log", int(args[1]), "not found")
    elif args == ["--day"]:
        saved = [p for p in (pathlib.Path.home() / "Downloads").glob("advent-dec-*.json") if re.fullmatch(r"advent-dec-\d+\.json", p.name)]
        if not saved:
            raise SystemExit("no advent-dec-N.json in Downloads")
        for p in saved:
            add(p)
        build()
        publish("Add " + ", ".join(p.stem[7:] for p in saved))
        for p in saved:
            p.unlink()
    else:   # [saved.json ...] [--publish]; the afternoon task uses --publish and pushes only when a video is new
        for p in (a for a in args if a != "--publish"):
            add(p)
        build()
        if "--publish" in args:
            publish("Advent videos")
