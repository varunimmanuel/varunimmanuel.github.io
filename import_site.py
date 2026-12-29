"""Copy pages and Perspectives posts from the Google Site into this folder."""
import datetime, json, pathlib, re, requests
from bs4 import BeautifulSoup
from markdownify import markdownify

BASE = "https://sites.google.com/view/varunimmanuelpremkumar/"
PAGES = ["person/likes", "science-philosophy/research", "science-philosophy/talks",
         "science-philosophy/themes", "science-philosophy/treatises",
         "educational/resources", "educational/experiments", "educational/practice"]
DATE = re.compile(r"(January|February|March|April|May|June|July|August|September|"
                  r"October|November|December),?\s+(\d+)(?:st|nd|rd|th)?,?\s+(\d{4})")

MARK = "XXPOSTXX"

def is_title(t):
    return len(t) < 250 and bool(DATE.search(t) or re.match(r"Perspectives (on|and) ", t))

def grab(path, split=False):
    r = requests.get(BASE + path, timeout=30); r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")
    main = soup.body
    for t in main.select('nav, header, footer, noscript, svg, [role="navigation"], '
                         '[role="banner"], [role="contentinfo"]'):
        t.decompose()
    for t in main.select('script, style, img, a[href^="#h."]'):
        t.decompose()
    if split:
        heads = main.find_all(re.compile("^h[1-6]$"))
        found = 0
        for h in heads:
            t = " ".join(h.get_text().split())
            if is_title(t):
                h.clear(); h.name = "p"; h.string = MARK + t + MARK
                found += 1
        if not found:
            print("No post headings found. Status", r.status_code, r.url)
            print("Headings:", [h.get_text()[:60] for h in heads][:15])
            print("Page text starts:", " ".join(main.get_text().split())[:300])
    text = markdownify(str(main), heading_style="ATX")
    text = re.split(r"(?m)^\s*(?:Google Sites|Report abuse|Page details|Page updated)\s*$", text)[0]
    text = re.sub(r"(?m)^.*(?:Search this site|Embedded Files|Skip to (?:main content|navigation)).*$", "", text)
    text = text.strip()
    print(f"  {path}: {len(text)} characters")
    return text

def save(file, meta, body):
    head = "".join(f"{k}: {json.dumps(v)}\n" for k, v in meta.items())
    pathlib.Path(file).write_text(f"---\n{head}---\n{{% raw %}}\n{body}\n{{% endraw %}}\n", encoding="utf-8")

for p in PAGES:
    try:
        save(p + ".md", {"layout": "default", "title": p.split("/")[1].title(),
                         "permalink": f"/{p}.html"}, grab(p))
        print("page", p)
    except Exception as e:
        print("FAILED", p, e)

parts = grab("person/perspectives", split=True).split(MARK)
n = 0
for title, body in zip(parts[1::2], parts[2::2]):
    title = " ".join(title.replace("*", "").split())
    m = DATE.search(title)
    if m:
        d = datetime.datetime.strptime(" ".join(m.groups()), "%B %d %Y").date()
        title = title[:m.start()].rstrip(" (,") or title
    else:
        d = datetime.date.today(); print("NO DATE (using today):", title)
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    save(f"_posts/{d}-{slug}.md", {"layout": "post", "title": title}, body.strip())
    n += 1
print(n, "posts imported")
