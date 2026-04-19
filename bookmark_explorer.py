#!/usr/bin/env python3
"""
Chrome Bookmark Explorer
========================
Parses your Chrome bookmarks and generates a beautiful, self-contained
interactive HTML dashboard with D3 charts.

Usage:
    python bookmark_explorer.py                    # auto-finds Chrome bookmarks
    python bookmark_explorer.py /path/to/Bookmarks # explicit path
    python bookmark_explorer.py bookmarks.json     # exported JSON
    python bookmark_explorer.py input.json out.html # custom output path
"""

import json
import os
import sys
import re
from datetime import datetime, timedelta
from urllib.parse import urlparse
from pathlib import Path
from collections import Counter, defaultdict


# ---------------------------------------------------------------------------
# Category rules: (name, [domains], [title_keywords])
# ---------------------------------------------------------------------------

CATEGORY_RULES = [
    ("AI Tools",
     ["openai.com","anthropic.com","claude.ai","chatgpt.com","perplexity.ai",
      "huggingface.co","replicate.com","together.ai","groq.com","mistral.ai",
      "cohere.com","v0.dev","cursor.sh","github.com/features/copilot","phind.com",
      "you.com","poe.com","character.ai","janitorai","inflection.ai","pi.ai",
      "kagi.com","bing.com/chat","bard.google.com","gemini.google.com"],
     ["chatgpt","claude ai","gpt-4","gpt4","openai","anthropic","ai assistant",
      "ai chatbot","llm","large language model","ai tool","ai platform","ai-powered",
      "ai automation","ai content","ai writer","ai marketing","ai sales","ai seo",
      "ai email","ai crm","aippt","ai landing","ai website","ai funnel","ai agent"]),

    ("Image/Design AI",
     ["midjourney.com","ideogram.ai","leonardo.ai","playground.ai","getimg.ai",
      "dezgo.com","nightcafe.studio","dreamstudio.ai","stability.ai","remove.bg",
      "cleanup.pictures","picwish.com","canva.com","crello.com","designify.com",
      "clipdrop.co"],
     ["image ai","ai image","ai art","dall-e","stable diffusion","midjourney",
      "text to image","image generator","ai photo","logo ai","design ai"]),

    ("Voice/Audio AI",
     ["elevenlabs.io","play.ht","murf.ai","lovo.ai","speechify.com","resemble.ai",
      "wellsaidlabs.com","descript.com","otter.ai","fireflies.ai","assemblyai.com",
      "deepgram.com","whisper.ai","suno.com","udio.com","soundraw.io","aiva.ai",
      "boomy.com"],
     ["voice ai","voice cloning","text to speech","tts","ai voice","ai audio",
      "podcast ai","ai music","voice generator","audio ai"]),

    ("Video AI",
     ["runwayml.com","pika.art","heygen.com","synthesia.io","invideo.io",
      "pictory.ai","veed.io","fliki.ai","steve.ai","d-id.com","colossyan.com",
      "vidyo.ai","klap.app","capcut.com","opus.pro","captions.ai"],
     ["video ai","ai video","text to video","video generator","ai avatar",
      "talking head","ai video creation"]),

    ("Dev/Code",
     ["github.com","gitlab.com","stackoverflow.com","developer.mozilla.org",
      "docs.python.org","npmjs.com","pypi.org","vercel.com","railway.app",
      "render.com","fly.io","netlify.com","heroku.com","dagger.io","replit.com",
      "codepen.io","codesandbox.io","jsfiddle.net"],
     ["api","developer","open source","framework","sdk","cli tool","terminal",
      "deployment","hosting","cloud platform","docker","kubernetes","devops",
      "component library","ui kit","tailwind","react","typescript","next.js",
      "node.js","python library"]),

    ("Marketing/Sales",
     ["hubspot.com","salesforce.com","gohighlevel.com","highlevel.com",
      "activecampaign.com","outboundengine.com","opensend.com","zerobounce.net",
      "acquisition.com","perfectwebinarsecrets.com","audiencelab.io",
      "coschedule.com","pageport.com"],
     ["lead gen","lead generation","landing page","webinar","funnel","conversion",
      "sales page","email list","outbound","inbound","crm","sales automation",
      "cold email","cold outreach","marketing strategy","growth hacking"]),

    ("No-Code/Builders",
     ["webflow.com","framer.com","bubble.io","glideapps.com","adalo.com",
      "softr.io","carrd.co","typedream.com","retool.com","appsmith.com",
      "budibase.com","tooljet.com","airtable.com","notion.so","coda.io",
      "zapier.com","make.com","n8n.io","activepieces.com"],
     ["no-code","nocode","no code","website builder","app builder","low-code",
      "drag and drop","visual builder","automation platform"]),

    ("SaaS Tools",
     ["slack.com","zoom.us","loom.com","linear.app","asana.com","monday.com",
      "clickup.com","intercom.com","zendesk.com","freshdesk.com","stripe.com",
      "paddle.com","lemonsqueezy.com"],
     ["saas","software as a service","team collaboration","project management",
      "customer support","payment processing"]),

    ("Productivity",
     ["notion.so","obsidian.md","roamresearch.com","logseq.com","remnote.com",
      "workflowy.com","craft.do","bear.app","todoist.com","ticktick.com",
      "things.culturedcode.com","fantastical.app"],
     ["productivity","note taking","task manager","knowledge base","second brain",
      "zettelkasten","personal knowledge"]),

    ("Social",
     ["twitter.com","x.com","linkedin.com","facebook.com","instagram.com",
      "tiktok.com","reddit.com","discord.com","telegram.org","whatsapp.com"],
     ["social media","community","viral","follower","engagement","influencer",
      "creator economy","ugc","short form video"]),

    ("Video/Media",
     ["youtube.com","vimeo.com","twitch.tv","spotify.com","netflix.com",
      "hulu.com","disneyplus.com","podcasts.apple.com","buzzsprout.com",
      "anchor.fm"],
     ["youtube channel","video course","podcast","streaming","watch",
      "tutorial video"]),

    ("Finance/Investing",
     ["investopedia.com","seekingalpha.com","fool.com","finance.yahoo.com",
      "bloomberg.com","wsj.com","marketwatch.com","coinbase.com","binance.com",
      "kraken.com","coingecko.com","coinmarketcap.com","quickbooks.com"],
     ["invest","stock market","crypto","bitcoin","ethereum","trading","portfolio",
      "dividend","venture capital","startup funding","ipo","fintech"]),

    ("Real Estate",
     ["zillow.com","redfin.com","realtor.com","loopnet.com","crexi.com",
      "biggerpockets.com","roofstock.com","fundrise.com"],
     ["real estate","property","mortgage","mls","rental","landlord","airbnb",
      "short term rental","multifamily","commercial property"]),

    ("Learning/Education",
     ["coursera.org","udemy.com","edx.org","khanacademy.org","skillshare.com",
      "udacity.com","pluralsight.com","linkedin.com/learning","masterclass.com",
      "teachable.com","thinkific.com","kajabi.com"],
     ["online course","tutorial","learn","education","certification","training",
      "bootcamp","workshop","webinar"]),

    ("Design/UI",
     ["dribbble.com","behance.net","figma.com","sketch.com","invision.com",
      "mobbin.com","saaspo.com","ui8.net","uiverse.io","mycolor.space",
      "coolors.co"],
     ["ui design","ux design","design inspiration","color palette","design system",
      "ui components","web design","landing page design"]),

    ("News/Community",
     ["techcrunch.com","producthunt.com","indiehackers.com",
      "hackernews.ycombinator.com","hn.algolia.com","dev.to","medium.com",
      "substack.com","newsletter"],
     ["news","startup news","tech news","community","indie hacker","side project",
      "product launch"]),

    ("GHL/Agency",
     ["gohighlevel.com","highlevel.com","ghlessentials.com","ghlguides.com",
      "appointwise.com"],
     ["go high level","ghl","highlevel","agency snapshot","white label agency"]),

    ("Health/Wellness",
     ["webmd.com","healthline.com","mayoclinic.org","myfitnesspal.com",
      "strava.com","whoop.com","oura.com","examine.com"],
     ["health","wellness","fitness","nutrition","diet","workout","mental health",
      "meditation","biohacking","supplement","longevity"]),

    ("Reference",
     ["wikipedia.org","en.wikipedia.org","docs.google.com","support.google.com",
      "support.apple.com","microsoft.com/en-us/support"],
     ["documentation","reference","guide","how to","wiki","faq","cheat sheet"]),
]

COLORS = {
    "AI Tools": "#22d3ee",
    "Marketing/Sales": "#f59e0b",
    "Dev/Code": "#a78bfa",
    "Social": "#34d399",
    "Real Estate": "#fb923c",
    "SaaS Tools": "#60a5fa",
    "Reference": "#94a3b8",
    "Productivity": "#4ade80",
    "News/Community": "#f472b6",
    "Learning/Education": "#fbbf24",
    "Video/Media": "#e879f9",
    "Design/UI": "#f9a8d4",
    "Health/Wellness": "#86efac",
    "GHL/Agency": "#fca5a5",
    "Voice/Audio AI": "#c4b5fd",
    "No-Code/Builders": "#67e8f9",
    "Finance/Investing": "#6ee7b7",
    "Image/Design AI": "#fde68a",
    "Video AI": "#ddd6fe",
    "Legal/Compliance": "#fecaca",
    "AI/Prompt Education": "#99f6e4",
    "SEO/Content": "#fed7aa",
    "E-Commerce": "#bbf7d0",
    "Email/Newsletter": "#e9d5ff",
    "Other": "#475569",
    "Educational": "#38bdf8",
}

CHROME_EPOCH = datetime(1601, 1, 1)


# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------

def find_chrome_bookmarks():
    """Auto-detect Chrome bookmarks file on macOS, Windows, and Linux."""
    candidates = []

    if sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
        for browser in ["Google/Chrome", "BraveSoftware/Brave-Browser",
                        "Microsoft Edge", "Chromium"]:
            for profile in ["Default", "Profile 1", "Profile 2", "Profile 3"]:
                candidates.append(base / browser / profile / "Bookmarks")

    elif sys.platform == "win32":
        local = Path(os.environ.get("LOCALAPPDATA", ""))
        for browser in [r"Google\Chrome\User Data",
                        r"BraveSoftware\Brave-Browser\User Data",
                        r"Microsoft\Edge\User Data"]:
            for profile in ["Default", "Profile 1", "Profile 2"]:
                candidates.append(local / browser / profile / "Bookmarks")

    else:  # Linux
        home = Path.home()
        for browser in [".config/google-chrome", ".config/chromium",
                        ".config/BraveSoftware/Brave-Browser"]:
            for profile in ["Default", "Profile 1"]:
                candidates.append(home / browser / profile / "Bookmarks")

    for path in candidates:
        if path.exists():
            return str(path)

    return None


def decode_chrome_timestamp(ts):
    """Convert Chrome's microsecond timestamp (since 1601-01-01) to datetime."""
    try:
        val = int(ts)
        if val == 0:
            return None
        return CHROME_EPOCH + timedelta(microseconds=val)
    except (ValueError, TypeError, OverflowError):
        return None


def extract_domain(url):
    """Extract the root domain from a URL."""
    try:
        parsed = urlparse(url)
        host = parsed.netloc or parsed.path
        host = host.lower().lstrip("www.")
        # strip port
        host = host.split(":")[0]
        return host
    except Exception:
        return ""


def categorize(title, domain):
    """Classify a bookmark into a category using domain + keyword rules."""
    title_lower = (title or "").lower()
    domain_lower = (domain or "").lower()

    for cat_name, domains, keywords in CATEGORY_RULES:
        # Check domain match (substring to handle subdomains)
        for d in domains:
            if d in domain_lower or domain_lower in d:
                return cat_name
        # Check title keyword match
        for kw in keywords:
            if kw in title_lower:
                return cat_name

    return "Other"


def _walk_node(node, folder_path, results):
    """Recursively walk bookmark tree nodes."""
    node_type = node.get("type", "")
    name = node.get("name", "")

    if node_type == "url":
        url = node.get("url", "")
        date_added = node.get("date_added", "0")
        dt = decode_chrome_timestamp(date_added)
        domain = extract_domain(url)
        category = categorize(name, domain)

        results.append({
            "t": name,
            "u": url,
            "d": domain,
            "c": category,
            "f": folder_path,
            "y": dt.year if dt else None,
            "m": f"{dt.year}-{dt.month:02d}" if dt else None,
            "dt": dt.strftime("%Y-%m-%d") if dt else None,
        })

    elif node_type == "folder":
        child_path = f"{folder_path}/{name}" if folder_path else name
        for child in node.get("children", []):
            _walk_node(child, child_path, results)

    # Handle root-level nodes (no explicit type)
    elif "children" in node:
        child_path = f"{folder_path}/{name}" if (folder_path and name) else (name or folder_path)
        for child in node.get("children", []):
            _walk_node(child, child_path, results)


def parse_bookmarks(path):
    """Load and flatten Chrome bookmarks JSON into a list of bookmark dicts."""
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    results = []
    roots = data.get("roots", {})

    for root_key in ["bookmark_bar", "other", "synced", "mobile"]:
        root_node = roots.get(root_key)
        if root_node:
            _walk_node(root_node, "", results)

    # Filter out non-http entries (chrome://, javascript:, etc.)
    results = [b for b in results if b["u"].startswith("http")]
    return results


# ---------------------------------------------------------------------------
# Payload builder
# ---------------------------------------------------------------------------

def build_payload(bookmarks):
    """Build the full data payload for the HTML dashboard."""
    # Category counts
    cat_counter = Counter(b["c"] for b in bookmarks)
    categories = sorted(cat_counter.items(), key=lambda x: x[1], reverse=True)

    # Timeline: monthly counts
    month_counter = Counter(b["m"] for b in bookmarks if b["m"])
    all_months = sorted(month_counter.keys())
    timeline = [[m, month_counter[m]] for m in all_months]

    # Top domains
    domain_counter = Counter(b["d"] for b in bookmarks if b["d"])
    top_domains = domain_counter.most_common(40)

    # Years
    year_counter = Counter(b["y"] for b in bookmarks if b["y"])
    years = sorted(year_counter.items())

    # Build graph (top 100 domains, edges within same category)
    top100_domains = [d for d, _ in domain_counter.most_common(100)]
    domain_to_cat = {}
    for b in bookmarks:
        if b["d"] and b["d"] not in domain_to_cat:
            domain_to_cat[b["d"]] = b["c"]

    nodes = []
    for i, dom in enumerate(top100_domains):
        cat = domain_to_cat.get(dom, "Other")
        nodes.append({
            "id": dom,
            "group": cat,
            "count": domain_counter[dom],
            "color": COLORS.get(cat, COLORS["Other"]),
        })

    # Edges: same category, limit to avoid clutter
    node_set = set(top100_domains)
    cat_to_domains = defaultdict(list)
    for dom in top100_domains:
        cat_to_domains[domain_to_cat.get(dom, "Other")].append(dom)

    links = []
    seen_links = set()
    for cat, doms in cat_to_domains.items():
        # Connect each domain to the next in its category group (chain, not full mesh)
        for i in range(len(doms) - 1):
            key = (doms[i], doms[i + 1])
            if key not in seen_links:
                seen_links.add(key)
                links.append({"source": doms[i], "target": doms[i + 1], "value": 1})

    return {
        "bookmarks": bookmarks,
        "categories": categories,
        "timeline": timeline,
        "topDomains": top_domains,
        "years": years,
        "colors": COLORS,
        "graph": {"nodes": nodes, "links": links},
    }


def build_story(payload):
    """Generate a personal story from the bookmark data."""
    bookmarks = payload["bookmarks"]
    categories = payload["categories"]
    timeline = payload["timeline"]

    total = len(bookmarks)
    top_cat, top_count = categories[0] if categories else ("bookmarks", total)
    top_pct = round(top_count / total * 100, 1) if total else 0

    years_with_data = sorted(set(b["y"] for b in bookmarks if b["y"]))
    year_range_str = ""
    if years_with_data:
        if len(years_with_data) == 1:
            year_range_str = str(years_with_data[0])
        else:
            year_range_str = f"{years_with_data[0]}–{years_with_data[-1]}"

    # Find peak month
    peak_month = ""
    peak_count = 0
    for m, c in timeline:
        if c > peak_count:
            peak_count = c
            peak_month = m

    peak_label = ""
    if peak_month:
        try:
            pm = datetime.strptime(peak_month, "%Y-%m")
            peak_label = pm.strftime("%B %Y")
        except ValueError:
            peak_label = peak_month

    # Top 3 categories for story
    top3 = categories[:3]

    # Category timeline data for area chart (top category only)
    cat_monthly = defaultdict(int)
    for b in bookmarks:
        if b["c"] == top_cat and b["m"]:
            cat_monthly[b["m"]] += 1

    cat_timeline = [[m, cat_monthly.get(m, 0)] for m, _ in timeline]

    other_count = next((c for n, c in categories if n == "Other"), 0)
    other_pct = round(other_count / total * 100, 1) if total else 0

    return {
        "total": total,
        "topCat": top_cat,
        "topPct": top_pct,
        "yearRange": year_range_str,
        "peakMonth": peak_label,
        "peakCount": peak_count,
        "top3": top3,
        "catTimeline": cat_timeline,
        "otherPct": other_pct,
        "topColor": COLORS.get(top_cat, COLORS["Other"]),
    }


# ---------------------------------------------------------------------------
# HTML generator
# ---------------------------------------------------------------------------

def generate_html(payload):
    """Generate the full self-contained HTML dashboard."""
    story = build_story(payload)

    # Compact JSON for embedding — strip bookmark URL for size, keep needed fields
    # Bookmarks: keep all fields since search needs them
    bookmarks_json = json.dumps(payload["bookmarks"], ensure_ascii=False, separators=(",", ":"))
    categories_json = json.dumps(payload["categories"], ensure_ascii=False, separators=(",", ":"))
    timeline_json = json.dumps(payload["timeline"], ensure_ascii=False, separators=(",", ":"))
    top_domains_json = json.dumps(payload["topDomains"], ensure_ascii=False, separators=(",", ":"))
    years_json = json.dumps(payload["years"], ensure_ascii=False, separators=(",", ":"))
    colors_json = json.dumps(payload["colors"], ensure_ascii=False, separators=(",", ":"))
    graph_json = json.dumps(payload["graph"], ensure_ascii=False, separators=(",", ":"))
    story_json = json.dumps(story, ensure_ascii=False, separators=(",", ":"))

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Chrome Bookmark Explorer</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
<script src="https://d3js.org/d3.v7.min.js"></script>
<style>
  *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}

  :root {{
    --bg: #0a0a0a;
    --surface: #111111;
    --surface2: #1a1a1a;
    --surface3: #222222;
    --border: #2a2a2a;
    --text: #f1f5f9;
    --text-muted: #64748b;
    --text-dim: #94a3b8;
    --accent: #22d3ee;
    --accent-glow: rgba(34,211,238,0.15);
    --accent-glow-strong: rgba(34,211,238,0.3);
    --radius: 12px;
    --radius-sm: 8px;
  }}

  html, body {{
    background: var(--bg);
    color: var(--text);
    font-family: 'Inter', -apple-system, sans-serif;
    font-size: 14px;
    min-height: 100vh;
    overflow-x: hidden;
  }}

  /* ---- Layout ---- */
  .app-header {{
    padding: 32px 48px 0;
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 16px;
  }}

  .app-title {{
    font-size: 22px;
    font-weight: 700;
    color: var(--text);
    letter-spacing: -0.5px;
  }}

  .app-title span {{
    color: var(--accent);
  }}

  .app-subtitle {{
    font-size: 13px;
    color: var(--text-muted);
    margin-top: 4px;
  }}

  .header-stats {{
    display: flex;
    gap: 24px;
    flex-wrap: wrap;
  }}

  .stat-pill {{
    background: var(--surface2);
    border: 1px solid var(--border);
    border-radius: 999px;
    padding: 6px 16px;
    font-size: 12px;
    color: var(--text-dim);
  }}

  .stat-pill strong {{
    color: var(--accent);
    font-weight: 600;
  }}

  /* ---- Tabs ---- */
  .tab-bar {{
    display: flex;
    gap: 4px;
    padding: 24px 48px 0;
    border-bottom: 1px solid var(--border);
    overflow-x: auto;
    scrollbar-width: none;
  }}

  .tab-bar::-webkit-scrollbar {{ display: none; }}

  .tab-btn {{
    background: none;
    border: none;
    color: var(--text-muted);
    font-family: inherit;
    font-size: 13px;
    font-weight: 500;
    padding: 10px 18px;
    cursor: pointer;
    border-bottom: 2px solid transparent;
    white-space: nowrap;
    transition: color 0.2s, border-color 0.2s;
    margin-bottom: -1px;
  }}

  .tab-btn:hover {{ color: var(--text-dim); }}

  .tab-btn.active {{
    color: var(--accent);
    border-bottom-color: var(--accent);
  }}

  /* ---- Tab Panels ---- */
  .tab-panel {{ display: none; padding: 32px 48px 64px; animation: fadeIn 0.3s ease; }}
  .tab-panel.active {{ display: block; }}

  @keyframes fadeIn {{ from {{ opacity: 0; transform: translateY(8px); }} to {{ opacity: 1; transform: translateY(0); }} }}

  /* ---- Cards ---- */
  .card {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 24px;
  }}

  .card-title {{
    font-size: 13px;
    font-weight: 600;
    color: var(--text-dim);
    text-transform: uppercase;
    letter-spacing: 0.8px;
    margin-bottom: 20px;
  }}

  .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }}
  .grid-3 {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; }}

  @media (max-width: 900px) {{
    .grid-2, .grid-3 {{ grid-template-columns: 1fr; }}
    .app-header, .tab-bar, .tab-panel {{ padding-left: 20px; padding-right: 20px; }}
  }}

  /* ---- Story Tab ---- */
  .story-hero {{
    text-align: center;
    padding: 60px 48px;
    background: radial-gradient(ellipse at center top, rgba(34,211,238,0.06) 0%, transparent 70%);
    border-bottom: 1px solid var(--border);
    margin: -32px -48px 40px;
  }}

  .story-hero-number {{
    font-size: 80px;
    font-weight: 800;
    color: var(--accent);
    line-height: 1;
    text-shadow: 0 0 60px rgba(34,211,238,0.4);
    letter-spacing: -3px;
  }}

  .story-hero-label {{
    font-size: 18px;
    color: var(--text-dim);
    margin-top: 12px;
    font-weight: 400;
  }}

  .story-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr 1fr;
    gap: 20px;
    margin-bottom: 32px;
  }}

  @media (max-width: 900px) {{ .story-grid {{ grid-template-columns: 1fr; }} }}

  .story-stat {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 24px;
    text-align: center;
    transition: border-color 0.2s;
  }}

  .story-stat:hover {{ border-color: var(--accent); box-shadow: 0 0 20px var(--accent-glow); }}

  .story-stat-value {{
    font-size: 36px;
    font-weight: 700;
    color: var(--accent);
    letter-spacing: -1px;
  }}

  .story-stat-label {{
    font-size: 12px;
    color: var(--text-muted);
    margin-top: 6px;
    text-transform: uppercase;
    letter-spacing: 0.6px;
  }}

  .story-stat-sub {{
    font-size: 13px;
    color: var(--text-dim);
    margin-top: 8px;
  }}

  .story-insight {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-left: 3px solid var(--accent);
    border-radius: var(--radius);
    padding: 20px 24px;
    margin-bottom: 20px;
    font-size: 15px;
    line-height: 1.7;
    color: var(--text-dim);
  }}

  .story-insight strong {{ color: var(--text); }}

  .story-chart-label {{
    font-size: 13px;
    font-weight: 600;
    color: var(--text-dim);
    text-transform: uppercase;
    letter-spacing: 0.8px;
    margin-bottom: 16px;
  }}

  /* ---- SVG / D3 ---- */
  svg text {{ fill: var(--text-dim); font-family: 'Inter', sans-serif; }}

  .domain-line {{ stroke: var(--border); stroke-width: 1; }}

  .tick line {{ stroke: var(--border); }}
  .tick text {{ fill: var(--text-muted); font-size: 11px; }}

  .axis-label {{ fill: var(--text-muted); font-size: 11px; }}

  /* ---- Category table ---- */
  .cat-table {{ width: 100%; border-collapse: collapse; }}
  .cat-table th {{
    text-align: left;
    font-size: 11px;
    font-weight: 600;
    color: var(--text-muted);
    text-transform: uppercase;
    letter-spacing: 0.6px;
    padding: 8px 12px;
    border-bottom: 1px solid var(--border);
  }}
  .cat-table td {{
    padding: 10px 12px;
    border-bottom: 1px solid var(--border);
    font-size: 13px;
    color: var(--text-dim);
    vertical-align: middle;
  }}
  .cat-table tr:last-child td {{ border-bottom: none; }}
  .cat-table tr:hover td {{ background: var(--surface2); }}

  .cat-dot {{
    display: inline-block;
    width: 10px; height: 10px;
    border-radius: 50%;
    margin-right: 8px;
    vertical-align: middle;
  }}

  .cat-bar-bg {{
    background: var(--surface3);
    border-radius: 999px;
    height: 4px;
    overflow: hidden;
    min-width: 60px;
  }}

  .cat-bar-fill {{
    height: 100%;
    border-radius: 999px;
    transition: width 0.6s ease;
  }}

  /* ---- Search tab ---- */
  .search-box {{
    width: 100%;
    background: var(--surface2);
    border: 1px solid var(--border);
    border-radius: var(--radius-sm);
    padding: 12px 16px;
    color: var(--text);
    font-family: inherit;
    font-size: 14px;
    outline: none;
    transition: border-color 0.2s, box-shadow 0.2s;
    margin-bottom: 16px;
  }}

  .search-box:focus {{
    border-color: var(--accent);
    box-shadow: 0 0 0 3px var(--accent-glow);
  }}

  .filter-pills {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 20px;
  }}

  .filter-pill {{
    background: var(--surface2);
    border: 1px solid var(--border);
    border-radius: 999px;
    padding: 4px 12px;
    font-size: 12px;
    color: var(--text-muted);
    cursor: pointer;
    transition: all 0.15s;
  }}

  .filter-pill:hover {{ border-color: var(--accent); color: var(--accent); }}
  .filter-pill.active {{
    background: var(--accent-glow);
    border-color: var(--accent);
    color: var(--accent);
  }}

  .bookmark-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
    gap: 12px;
  }}

  .bookmark-card {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius-sm);
    padding: 14px 16px;
    cursor: pointer;
    transition: border-color 0.15s, box-shadow 0.15s, transform 0.15s;
    position: relative;
    overflow: hidden;
  }}

  .bookmark-card:hover {{
    border-color: var(--accent);
    box-shadow: 0 4px 20px var(--accent-glow);
    transform: translateY(-2px);
  }}

  .bookmark-card-header {{
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 8px;
  }}

  .bookmark-favicon {{
    width: 20px; height: 20px;
    border-radius: 50%;
    flex-shrink: 0;
    object-fit: cover;
    background: var(--surface3);
  }}

  .bookmark-title {{
    font-size: 13px;
    font-weight: 500;
    color: var(--text);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    flex: 1;
  }}

  .bookmark-domain {{
    font-size: 11px;
    color: var(--text-muted);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}

  .bookmark-cat-pill {{
    display: inline-block;
    margin-top: 8px;
    padding: 2px 8px;
    border-radius: 999px;
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 0.3px;
    opacity: 0.85;
  }}

  /* ---- Preview tooltip ---- */
  .preview-tooltip {{
    position: fixed;
    z-index: 9999;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    box-shadow: 0 20px 60px rgba(0,0,0,0.6);
    overflow: hidden;
    pointer-events: none;
    opacity: 0;
    transition: opacity 0.2s;
    width: 340px;
  }}

  .preview-tooltip.visible {{ opacity: 1; }}

  .preview-img {{
    width: 100%;
    height: 200px;
    object-fit: cover;
    display: block;
    background: var(--surface2);
  }}

  .preview-info {{
    padding: 12px 14px;
  }}

  .preview-title {{
    font-size: 13px;
    font-weight: 600;
    color: var(--text);
    margin-bottom: 4px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}

  .preview-url {{
    font-size: 11px;
    color: var(--text-muted);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}

  /* ---- Graph ---- */
  #graph-container {{
    width: 100%;
    height: 600px;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    overflow: hidden;
    position: relative;
  }}

  #graph-container svg {{
    width: 100%;
    height: 100%;
  }}

  .graph-legend {{
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    margin-top: 16px;
  }}

  .graph-legend-item {{
    display: flex;
    align-items: center;
    gap: 6px;
    font-size: 12px;
    color: var(--text-muted);
  }}

  .graph-legend-dot {{
    width: 10px; height: 10px;
    border-radius: 50%;
    flex-shrink: 0;
  }}

  /* ---- Year filter ---- */
  .year-filter {{
    background: var(--surface2);
    border: 1px solid var(--border);
    border-radius: var(--radius-sm);
    padding: 6px 12px;
    color: var(--text);
    font-family: inherit;
    font-size: 13px;
    outline: none;
    cursor: pointer;
  }}

  /* ---- Scrollbar ---- */
  ::-webkit-scrollbar {{ width: 6px; height: 6px; }}
  ::-webkit-scrollbar-track {{ background: var(--bg); }}
  ::-webkit-scrollbar-thumb {{ background: var(--border); border-radius: 3px; }}
  ::-webkit-scrollbar-thumb:hover {{ background: var(--text-muted); }}

  /* ---- Tooltip ---- */
  .d3-tip {{
    position: absolute;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius-sm);
    padding: 8px 12px;
    font-size: 12px;
    color: var(--text-dim);
    pointer-events: none;
    opacity: 0;
    transition: opacity 0.15s;
    z-index: 100;
    white-space: nowrap;
  }}

  .d3-tip.visible {{ opacity: 1; }}

  .load-more-btn {{
    display: block;
    margin: 20px auto 0;
    background: var(--surface2);
    border: 1px solid var(--border);
    border-radius: var(--radius-sm);
    padding: 10px 24px;
    color: var(--text-dim);
    font-family: inherit;
    font-size: 13px;
    cursor: pointer;
    transition: all 0.15s;
  }}

  .load-more-btn:hover {{
    border-color: var(--accent);
    color: var(--accent);
  }}
</style>
</head>
<body>

<!-- Data -->
<script>
  const DATA = {{
    bookmarks: {bookmarks_json},
    categories: {categories_json},
    timeline: {timeline_json},
    topDomains: {top_domains_json},
    years: {years_json},
    colors: {colors_json},
    graph: {graph_json},
    story: {story_json}
  }};
</script>

<!-- Header -->
<header class="app-header">
  <div>
    <div class="app-title">Bookmark <span>Explorer</span></div>
    <div class="app-subtitle">Your personal knowledge map</div>
  </div>
  <div class="header-stats" id="header-stats"></div>
</header>

<!-- Tabs -->
<nav class="tab-bar">
  <button class="tab-btn active" onclick="switchTab('story')">Your Story</button>
  <button class="tab-btn" onclick="switchTab('overview')">Overview</button>
  <button class="tab-btn" onclick="switchTab('timeline')">Timeline</button>
  <button class="tab-btn" onclick="switchTab('categories')">Categories</button>
  <button class="tab-btn" onclick="switchTab('graph')">Graph View</button>
  <button class="tab-btn" onclick="switchTab('search')">Search &amp; Browse</button>
</nav>

<!-- Panels -->
<main>

<!-- YOUR STORY -->
<div class="tab-panel active" id="tab-story">
  <div class="story-hero">
    <div class="story-hero-number" id="story-total">0</div>
    <div class="story-hero-label">bookmarks — a map of your curiosity</div>
  </div>
  <div class="story-grid" id="story-grid"></div>
  <div id="story-insights"></div>
  <div class="card">
    <div class="story-chart-label" id="story-chart-label">Top category growth over time</div>
    <svg id="story-chart" style="width:100%;height:220px;"></svg>
  </div>
</div>

<!-- OVERVIEW -->
<div class="tab-panel" id="tab-overview">
  <div class="grid-2" style="margin-bottom:20px;">
    <div class="card">
      <div class="card-title">By Category</div>
      <svg id="donut-chart" style="width:100%;height:280px;"></svg>
    </div>
    <div class="card">
      <div class="card-title">Category Breakdown</div>
      <div style="overflow-y:auto;max-height:280px;">
        <table class="cat-table" id="cat-table"></table>
      </div>
    </div>
  </div>
  <div class="card">
    <div class="card-title">Top Domains</div>
    <svg id="domain-chart" style="width:100%;height:360px;"></svg>
  </div>
</div>

<!-- TIMELINE -->
<div class="tab-panel" id="tab-timeline">
  <div class="card" style="margin-bottom:20px;">
    <div class="card-title">Bookmarks Saved Per Month</div>
    <svg id="area-chart" style="width:100%;height:260px;"></svg>
  </div>
  <div class="card">
    <div class="card-title">By Year</div>
    <svg id="year-chart" style="width:100%;height:220px;"></svg>
  </div>
</div>

<!-- CATEGORIES -->
<div class="tab-panel" id="tab-categories">
  <div style="display:flex;align-items:center;gap:12px;margin-bottom:20px;">
    <select class="year-filter" id="year-filter" onchange="renderCategoryBars()">
      <option value="all">All Years</option>
    </select>
    <span style="font-size:12px;color:var(--text-muted);">Filter by year</span>
  </div>
  <div class="card">
    <div class="card-title">Category Counts</div>
    <svg id="cat-bars" style="width:100%;height:520px;"></svg>
  </div>
</div>

<!-- GRAPH -->
<div class="tab-panel" id="tab-graph">
  <div class="card" style="margin-bottom:16px;padding:12px 16px;">
    <span style="font-size:12px;color:var(--text-muted);">Force-directed graph of your top domains, clustered by category. Scroll to zoom, drag to pan.</span>
  </div>
  <div id="graph-container"></div>
  <div class="graph-legend" id="graph-legend"></div>
</div>

<!-- SEARCH -->
<div class="tab-panel" id="tab-search">
  <input type="search" class="search-box" id="search-input" placeholder="Search bookmarks by title or domain..." oninput="renderSearch()">
  <div class="filter-pills" id="filter-pills"></div>
  <div id="search-results" class="bookmark-grid"></div>
  <button class="load-more-btn" id="load-more-btn" onclick="loadMore()" style="display:none;">Load more</button>
</div>

</main>

<!-- Preview Tooltip -->
<div class="preview-tooltip" id="preview-tooltip">
  <img class="preview-img" id="preview-img" src="" alt="">
  <div class="preview-info">
    <div class="preview-title" id="preview-title"></div>
    <div class="preview-url" id="preview-url"></div>
  </div>
</div>

<!-- D3 Tooltip -->
<div class="d3-tip" id="d3-tip"></div>

<script>
// ============================================================
// App State
// ============================================================
let activeTab = 'story';
let activeCategory = 'all';
let searchPage = 0;
const PAGE_SIZE = 60;
let filteredBookmarks = [];
let previewTimer = null;
let chartsRendered = {{}};

// ============================================================
// Tab switching
// ============================================================
function switchTab(name) {{
  document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.getElementById('tab-' + name).classList.add('active');
  event.target.classList.add('active');
  activeTab = name;

  // Lazy-render charts
  if (!chartsRendered[name]) {{
    chartsRendered[name] = true;
    if (name === 'overview') {{ renderDonut(); renderCatTable(); renderDomainBars(); }}
    else if (name === 'timeline') {{ renderAreaChart(); renderYearChart(); }}
    else if (name === 'categories') {{ populateYearFilter(); renderCategoryBars(); }}
    else if (name === 'graph') {{ renderGraph(); }}
    else if (name === 'search') {{ renderSearch(); }}
  }}
}}

// ============================================================
// Utilities
// ============================================================
function fmtNum(n) {{ return n.toLocaleString(); }}

function getColor(cat) {{
  return DATA.colors[cat] || '#475569';
}}

function hexToRgba(hex, a) {{
  const r = parseInt(hex.slice(1,3),16);
  const g = parseInt(hex.slice(3,5),16);
  const b = parseInt(hex.slice(5,7),16);
  return `rgba(${{r}},${{g}},${{b}},${{a}})`;
}}

const tip = document.getElementById('d3-tip');
function showTip(evt, html) {{
  tip.innerHTML = html;
  tip.classList.add('visible');
  moveTip(evt);
}}
function moveTip(evt) {{
  const x = evt.clientX, y = evt.clientY;
  const tw = tip.offsetWidth, th = tip.offsetHeight;
  const vw = window.innerWidth, vh = window.innerHeight;
  tip.style.left = (x + 14 + tw > vw ? x - tw - 14 : x + 14) + 'px';
  tip.style.top  = (y + 14 + th > vh ? y - th - 14 : y + 14) + 'px';
}}
function hideTip() {{ tip.classList.remove('visible'); }}

// ============================================================
// Header stats
// ============================================================
function renderHeader() {{
  const s = DATA.story;
  const years = DATA.years;
  const ys = years.map(y => y[0]);
  const range = ys.length > 1 ? ys[0] + '–' + ys[ys.length-1] : (ys[0] || '');
  const el = document.getElementById('header-stats');
  el.innerHTML = `
    <div class="stat-pill"><strong>${{fmtNum(DATA.bookmarks.length)}}</strong> bookmarks</div>
    <div class="stat-pill"><strong>${{DATA.categories.length}}</strong> categories</div>
    <div class="stat-pill"><strong>${{range}}</strong></div>
  `;
}}

// ============================================================
// YOUR STORY TAB
// ============================================================
function renderStory() {{
  const s = DATA.story;

  // Hero number — count up animation
  const el = document.getElementById('story-total');
  let start = 0, end = s.total, dur = 1200;
  const step = Math.ceil(end / (dur / 16));
  const timer = setInterval(() => {{
    start = Math.min(start + step, end);
    el.textContent = fmtNum(start);
    if (start >= end) clearInterval(timer);
  }}, 16);

  // Stats grid
  const grid = document.getElementById('story-grid');
  const top3 = s.top3 || [];
  const stats = [
    {{
      value: s.topCat,
      label: 'Top category',
      sub: `${{s.topPct}}% of all bookmarks`,
      isText: true,
      color: s.topColor,
    }},
    {{
      value: s.yearRange || '—',
      label: 'Years of history',
      sub: 'your timeline',
      isText: true,
      color: '#a78bfa',
    }},
    {{
      value: s.peakCount,
      label: 'Peak month',
      sub: s.peakMonth || '',
      isText: false,
      color: '#f59e0b',
    }},
  ];

  grid.innerHTML = stats.map(st => `
    <div class="story-stat">
      <div class="story-stat-value" style="color:${{st.color}};font-size:${{st.isText ? '22px' : '36px'}};">${{st.isText ? st.value : fmtNum(st.value)}}</div>
      <div class="story-stat-label">${{st.label}}</div>
      <div class="story-stat-sub">${{st.sub}}</div>
    </div>
  `).join('');

  // Insights
  const ins = document.getElementById('story-insights');
  const top3html = (s.top3 || []).slice(0,3).map((cc, i) => {{
    const pct = (cc[1] / s.total * 100).toFixed(1);
    return `<span style="color:${{getColor(cc[0])}}">●</span> <strong>${{cc[0]}}</strong> (${{pct}}%)`;
  }}).join(' &nbsp;·&nbsp; ');

  ins.innerHTML = `
    <div class="story-insight">
      You've saved <strong>${{fmtNum(s.total)}} bookmarks</strong> spanning ${{s.yearRange ? '<strong>' + s.yearRange + '</strong>' : 'multiple years'}}.
      Your peak collecting month was <strong>${{s.peakMonth || '—'}}</strong> with <strong>${{fmtNum(s.peakCount)}} saves</strong>.
    </div>
    <div class="story-insight">
      Your top three categories: ${{top3html}}.
      <strong>${{s.topCat}}</strong> alone accounts for <strong>${{s.topPct}}%</strong> of everything you've collected.
    </div>
    ${{s.otherPct > 20 ? `<div class="story-insight">
      <strong>${{s.otherPct}}% "Other"</strong> — that's normal. It reflects the long tail of unique domains you explore that don't fit a single niche. It means your curiosity goes beyond categories.
    </div>` : ''}}
  `;

  // Area chart — top category monthly
  renderStoryChart();
}}

function renderStoryChart() {{
  const s = DATA.story;
  const data = (s.catTimeline || []).filter(d => d[1] > 0);
  if (!data.length) return;

  document.getElementById('story-chart-label').textContent =
    `"${{s.topCat}}" saves over time`;

  const svg = d3.select('#story-chart');
  const rect = document.getElementById('story-chart').getBoundingClientRect();
  const W = rect.width || 800, H = 220;
  const m = {{top:10, right:20, bottom:40, left:40}};
  const iw = W - m.left - m.right, ih = H - m.top - m.bottom;

  svg.attr('viewBox', `0 0 ${{W}} ${{H}}`).attr('preserveAspectRatio','xMidYMid meet');
  svg.selectAll('*').remove();

  const g = svg.append('g').attr('transform', `translate(${{m.left}},${{m.top}})`);

  const xScale = d3.scalePoint()
    .domain(data.map(d => d[0]))
    .range([0, iw]).padding(0.1);

  const yScale = d3.scaleLinear()
    .domain([0, d3.max(data, d => d[1]) * 1.15])
    .range([ih, 0]);

  // Grid lines
  g.append('g').attr('class','grid')
    .call(d3.axisLeft(yScale).ticks(4).tickSize(-iw).tickFormat(''))
    .call(g2 => g2.select('.domain').remove())
    .call(g2 => g2.selectAll('.tick line').attr('stroke','#2a2a2a').attr('stroke-dasharray','3,3'));

  const area = d3.area()
    .x(d => xScale(d[0]))
    .y0(ih)
    .y1(d => yScale(d[1]))
    .curve(d3.curveCatmullRom.alpha(0.5));

  const line = d3.line()
    .x(d => xScale(d[0]))
    .y(d => yScale(d[1]))
    .curve(d3.curveCatmullRom.alpha(0.5));

  const gradId = 'storyGrad';
  const defs = svg.append('defs');
  const grad = defs.append('linearGradient').attr('id', gradId).attr('x1','0').attr('y1','0').attr('x2','0').attr('y2','1');
  grad.append('stop').attr('offset','0%').attr('stop-color', s.topColor).attr('stop-opacity', 0.4);
  grad.append('stop').attr('offset','100%').attr('stop-color', s.topColor).attr('stop-opacity', 0.02);

  g.append('path').datum(data).attr('d', area)
    .attr('fill', `url(#${{gradId}})`);

  g.append('path').datum(data).attr('d', line)
    .attr('fill','none').attr('stroke', s.topColor).attr('stroke-width', 2.5);

  // X axis — show every 6th label
  const xLabels = data.filter((_, i) => i % Math.ceil(data.length / 12) === 0).map(d => d[0]);
  g.append('g').attr('transform', `translate(0,${{ih}})`)
    .call(d3.axisBottom(xScale)
      .tickValues(xLabels)
      .tickFormat(m => m.slice(0, 7)))
    .call(ax => ax.select('.domain').attr('stroke','#2a2a2a'))
    .call(ax => ax.selectAll('.tick line').remove())
    .call(ax => ax.selectAll('.tick text').attr('fill','#64748b').attr('font-size','10px'));

  g.append('g').call(d3.axisLeft(yScale).ticks(4))
    .call(ax => ax.select('.domain').remove())
    .call(ax => ax.selectAll('.tick line').remove())
    .call(ax => ax.selectAll('.tick text').attr('fill','#64748b').attr('font-size','10px'));
}}

// ============================================================
// OVERVIEW — Donut
// ============================================================
function renderDonut() {{
  const cats = DATA.categories.slice(0, 12);
  const total = DATA.bookmarks.length;

  const svgEl = document.getElementById('donut-chart');
  const W = svgEl.getBoundingClientRect().width || 400;
  const H = 280;
  const R = Math.min(W, H) / 2 - 20;
  const IR = R * 0.55;

  const svg = d3.select('#donut-chart')
    .attr('viewBox', `0 0 ${{W}} ${{H}}`)
    .attr('preserveAspectRatio', 'xMidYMid meet');
  svg.selectAll('*').remove();

  const g = svg.append('g').attr('transform', `translate(${{W/2}},${{H/2}})`);

  const pie = d3.pie().value(d => d[1]).sort(null);
  const arc = d3.arc().innerRadius(IR).outerRadius(R);
  const arcHover = d3.arc().innerRadius(IR).outerRadius(R + 8);

  const arcs = g.selectAll('.arc').data(pie(cats)).enter().append('g');

  arcs.append('path')
    .attr('d', arc)
    .attr('fill', d => getColor(d.data[0]))
    .attr('stroke', '#0a0a0a')
    .attr('stroke-width', 2)
    .style('cursor','pointer')
    .on('mouseover', function(evt, d) {{
      d3.select(this).transition().duration(150).attr('d', arcHover);
      const pct = (d.data[1] / total * 100).toFixed(1);
      showTip(evt, `<strong style="color:${{getColor(d.data[0])}}">${{d.data[0]}}</strong><br>${{fmtNum(d.data[1])}} &nbsp;·&nbsp; ${{pct}}%`);
    }})
    .on('mousemove', moveTip)
    .on('mouseout', function(evt, d) {{
      d3.select(this).transition().duration(150).attr('d', arc);
      hideTip();
    }});

  // Center label
  g.append('text').attr('text-anchor','middle').attr('dy','-0.3em')
    .attr('fill','#f1f5f9').attr('font-size','28px').attr('font-weight','700')
    .text(fmtNum(total));
  g.append('text').attr('text-anchor','middle').attr('dy','1.4em')
    .attr('fill','#64748b').attr('font-size','11px').text('bookmarks');
}}

// ============================================================
// OVERVIEW — Category Table
// ============================================================
function renderCatTable() {{
  const cats = DATA.categories;
  const total = DATA.bookmarks.length;
  const maxCount = cats[0] ? cats[0][1] : 1;

  const table = document.getElementById('cat-table');
  table.innerHTML = `<thead><tr>
    <th>Category</th><th style="text-align:right">Count</th><th style="text-align:right">%</th><th style="min-width:80px"></th>
  </tr></thead>`;

  const tbody = table.createTBody();
  cats.forEach(([cat, count]) => {{
    const pct = (count / total * 100).toFixed(1);
    const barW = (count / maxCount * 100).toFixed(1);
    const color = getColor(cat);
    const tr = tbody.insertRow();
    tr.innerHTML = `
      <td><span class="cat-dot" style="background:${{color}}"></span>${{cat}}</td>
      <td style="text-align:right;font-weight:600;color:var(--text)">${{fmtNum(count)}}</td>
      <td style="text-align:right;color:var(--text-muted)">${{pct}}%</td>
      <td>
        <div class="cat-bar-bg"><div class="cat-bar-fill" style="width:${{barW}}%;background:${{color}}"></div></div>
      </td>
    `;
  }});
}}

// ============================================================
// OVERVIEW — Domain Bars
// ============================================================
function renderDomainBars() {{
  const data = DATA.topDomains.slice(0, 30);
  const svgEl = document.getElementById('domain-chart');
  const W = svgEl.getBoundingClientRect().width || 800;
  const H = 360;
  const m = {{top:10, right:20, bottom:60, left:140}};
  const iw = W - m.left - m.right, ih = H - m.top - m.bottom;

  const svg = d3.select('#domain-chart')
    .attr('viewBox', `0 0 ${{W}} ${{H}}`)
    .attr('preserveAspectRatio', 'xMidYMid meet');
  svg.selectAll('*').remove();

  const g = svg.append('g').attr('transform', `translate(${{m.left}},${{m.top}})`);

  const yScale = d3.scaleBand().domain(data.map(d => d[0])).range([0, ih]).padding(0.25);
  const xScale = d3.scaleLinear().domain([0, d3.max(data, d => d[1])]).range([0, iw]);

  // Find category for each domain
  const domCat = {{}};
  DATA.bookmarks.forEach(b => {{ if (b.d && !domCat[b.d]) domCat[b.d] = b.c; }});

  g.selectAll('.bar')
    .data(data).enter().append('rect')
    .attr('x', 0).attr('y', d => yScale(d[0]))
    .attr('width', d => xScale(d[1])).attr('height', yScale.bandwidth())
    .attr('fill', d => getColor(domCat[d[0]] || 'Other'))
    .attr('rx', 3)
    .style('cursor','pointer')
    .on('mouseover', (evt, d) => showTip(evt, `<strong>${{d[0]}}</strong><br>${{fmtNum(d[1])}} bookmarks`))
    .on('mousemove', moveTip)
    .on('mouseout', hideTip);

  g.selectAll('.bar-label')
    .data(data).enter().append('text')
    .attr('x', d => xScale(d[1]) + 6).attr('y', d => yScale(d[0]) + yScale.bandwidth() / 2)
    .attr('dy', '0.35em').attr('fill','#64748b').attr('font-size','11px')
    .text(d => d[1]);

  g.append('g').attr('transform', `translate(0,${{ih}})`)
    .call(d3.axisBottom(xScale).ticks(5))
    .call(ax => ax.select('.domain').attr('stroke','#2a2a2a'))
    .call(ax => ax.selectAll('.tick line').attr('stroke','#2a2a2a'))
    .call(ax => ax.selectAll('.tick text').attr('fill','#64748b').attr('font-size','10px'));

  g.append('g')
    .call(d3.axisLeft(yScale))
    .call(ax => ax.select('.domain').remove())
    .call(ax => ax.selectAll('.tick line').remove())
    .call(ax => ax.selectAll('.tick text').attr('fill','#94a3b8').attr('font-size','11px'));
}}

// ============================================================
// TIMELINE — Area Chart
// ============================================================
function renderAreaChart() {{
  const data = DATA.timeline;
  if (!data.length) return;

  const svgEl = document.getElementById('area-chart');
  const W = svgEl.getBoundingClientRect().width || 800;
  const H = 260;
  const m = {{top:10, right:20, bottom:40, left:45}};
  const iw = W - m.left - m.right, ih = H - m.top - m.bottom;

  const svg = d3.select('#area-chart')
    .attr('viewBox', `0 0 ${{W}} ${{H}}`)
    .attr('preserveAspectRatio', 'xMidYMid meet');
  svg.selectAll('*').remove();

  const g = svg.append('g').attr('transform', `translate(${{m.left}},${{m.top}})`);

  const xScale = d3.scalePoint().domain(data.map(d => d[0])).range([0, iw]).padding(0.1);
  const yScale = d3.scaleLinear().domain([0, d3.max(data, d => d[1]) * 1.15]).range([ih, 0]);

  g.append('g').attr('class','grid')
    .call(d3.axisLeft(yScale).ticks(4).tickSize(-iw).tickFormat(''))
    .call(g2 => g2.select('.domain').remove())
    .call(g2 => g2.selectAll('.tick line').attr('stroke','#1e1e1e'));

  const defs = svg.append('defs');
  const grad = defs.append('linearGradient').attr('id','areaGrad').attr('x1','0').attr('y1','0').attr('x2','0').attr('y2','1');
  grad.append('stop').attr('offset','0%').attr('stop-color','#22d3ee').attr('stop-opacity',0.35);
  grad.append('stop').attr('offset','100%').attr('stop-color','#22d3ee').attr('stop-opacity',0.02);

  const area = d3.area().x(d => xScale(d[0])).y0(ih).y1(d => yScale(d[1])).curve(d3.curveCatmullRom.alpha(0.5));
  const line = d3.line().x(d => xScale(d[0])).y(d => yScale(d[1])).curve(d3.curveCatmullRom.alpha(0.5));

  g.append('path').datum(data).attr('d', area).attr('fill','url(#areaGrad)');
  g.append('path').datum(data).attr('d', line).attr('fill','none').attr('stroke','#22d3ee').attr('stroke-width',2);

  // Hover overlay
  const overlay = g.append('rect')
    .attr('width', iw).attr('height', ih).attr('fill','none').attr('pointer-events','all');

  const vline = g.append('line').attr('stroke','#22d3ee').attr('stroke-width',1)
    .attr('stroke-dasharray','4,3').attr('y1',0).attr('y2',ih).attr('opacity',0);

  overlay.on('mousemove', function(evt) {{
    const [mx] = d3.pointer(evt, this);
    const domain = xScale.domain();
    const step = iw / (domain.length - 1);
    const idx = Math.max(0, Math.min(domain.length - 1, Math.round(mx / step)));
    const d = data[idx];
    if (!d) return;
    const x = xScale(d[0]);
    vline.attr('x1', x).attr('x2', x).attr('opacity', 1);
    showTip(evt, `<strong>${{d[0]}}</strong><br>${{fmtNum(d[1])}} saves`);
  }}).on('mouseout', () => {{ vline.attr('opacity',0); hideTip(); }});

  // X axis — sample labels
  const step = Math.ceil(data.length / 14);
  const ticks = data.filter((_, i) => i % step === 0).map(d => d[0]);
  g.append('g').attr('transform', `translate(0,${{ih}})`)
    .call(d3.axisBottom(xScale).tickValues(ticks).tickFormat(m => m.slice(0,7)))
    .call(ax => ax.select('.domain').attr('stroke','#2a2a2a'))
    .call(ax => ax.selectAll('.tick line').remove())
    .call(ax => ax.selectAll('.tick text').attr('fill','#64748b').attr('font-size','10px'));

  g.append('g').call(d3.axisLeft(yScale).ticks(4))
    .call(ax => ax.select('.domain').remove())
    .call(ax => ax.selectAll('.tick line').remove())
    .call(ax => ax.selectAll('.tick text').attr('fill','#64748b').attr('font-size','10px'));
}}

// ============================================================
// TIMELINE — Year Bar Chart
// ============================================================
function renderYearChart() {{
  const data = DATA.years;
  if (!data.length) return;

  const svgEl = document.getElementById('year-chart');
  const W = svgEl.getBoundingClientRect().width || 800;
  const H = 220;
  const m = {{top:10, right:20, bottom:40, left:55}};
  const iw = W - m.left - m.right, ih = H - m.top - m.bottom;

  const svg = d3.select('#year-chart')
    .attr('viewBox', `0 0 ${{W}} ${{H}}`)
    .attr('preserveAspectRatio', 'xMidYMid meet');
  svg.selectAll('*').remove();

  const g = svg.append('g').attr('transform', `translate(${{m.left}},${{m.top}})`);

  const xScale = d3.scaleBand().domain(data.map(d => String(d[0]))).range([0, iw]).padding(0.3);
  const yScale = d3.scaleLinear().domain([0, d3.max(data, d => d[1]) * 1.15]).range([ih, 0]);

  g.append('g').attr('class','grid')
    .call(d3.axisLeft(yScale).ticks(4).tickSize(-iw).tickFormat(''))
    .call(g2 => g2.select('.domain').remove())
    .call(g2 => g2.selectAll('.tick line').attr('stroke','#1e1e1e'));

  g.selectAll('.bar').data(data).enter().append('rect')
    .attr('x', d => xScale(String(d[0])))
    .attr('y', d => yScale(d[1]))
    .attr('width', xScale.bandwidth())
    .attr('height', d => ih - yScale(d[1]))
    .attr('fill', '#22d3ee')
    .attr('rx', 4)
    .attr('opacity', 0.85)
    .on('mouseover', (evt, d) => showTip(evt, `<strong>${{d[0]}}</strong><br>${{fmtNum(d[1])}} bookmarks`))
    .on('mousemove', moveTip)
    .on('mouseout', hideTip);

  g.selectAll('.bar-label').data(data).enter().append('text')
    .attr('x', d => xScale(String(d[0])) + xScale.bandwidth()/2)
    .attr('y', d => yScale(d[1]) - 6).attr('text-anchor','middle')
    .attr('fill','#94a3b8').attr('font-size','11px').text(d => fmtNum(d[1]));

  g.append('g').attr('transform', `translate(0,${{ih}})`)
    .call(d3.axisBottom(xScale))
    .call(ax => ax.select('.domain').attr('stroke','#2a2a2a'))
    .call(ax => ax.selectAll('.tick line').remove())
    .call(ax => ax.selectAll('.tick text').attr('fill','#94a3b8').attr('font-size','12px'));

  g.append('g').call(d3.axisLeft(yScale).ticks(4))
    .call(ax => ax.select('.domain').remove())
    .call(ax => ax.selectAll('.tick line').remove())
    .call(ax => ax.selectAll('.tick text').attr('fill','#64748b').attr('font-size','10px'));
}}

// ============================================================
// CATEGORIES — Horizontal Bars
// ============================================================
function populateYearFilter() {{
  const sel = document.getElementById('year-filter');
  DATA.years.forEach(([y]) => {{
    const opt = document.createElement('option');
    opt.value = String(y); opt.textContent = String(y);
    sel.appendChild(opt);
  }});
}}

function renderCategoryBars() {{
  const yearVal = document.getElementById('year-filter').value;
  const bmarks = yearVal === 'all' ? DATA.bookmarks
    : DATA.bookmarks.filter(b => String(b.y) === yearVal);

  const cats = DATA.categories.map(([cat]) => cat);
  const counts = {{}};
  cats.forEach(c => counts[c] = 0);
  bmarks.forEach(b => {{ if (counts[b.c] !== undefined) counts[b.c]++; }});

  const data = cats.map(c => [c, counts[c]]).sort((a,b) => b[1]-a[1]);

  const svgEl = document.getElementById('cat-bars');
  const W = svgEl.getBoundingClientRect().width || 800;
  const H = 520;
  const m = {{top:10, right:60, bottom:20, left:160}};
  const iw = W - m.left - m.right, ih = H - m.top - m.bottom;

  const svg = d3.select('#cat-bars')
    .attr('viewBox', `0 0 ${{W}} ${{H}}`)
    .attr('preserveAspectRatio', 'xMidYMid meet');
  svg.selectAll('*').remove();

  const g = svg.append('g').attr('transform', `translate(${{m.left}},${{m.top}})`);

  const yScale = d3.scaleBand().domain(data.map(d => d[0])).range([0, ih]).padding(0.3);
  const xScale = d3.scaleLinear().domain([0, d3.max(data, d => d[1]) || 1]).range([0, iw]);

  g.selectAll('.bar').data(data).enter().append('rect')
    .attr('y', d => yScale(d[0])).attr('x', 0)
    .attr('height', yScale.bandwidth())
    .attr('width', d => xScale(d[1]))
    .attr('fill', d => getColor(d[0]))
    .attr('rx', 3)
    .attr('opacity', 0.9)
    .on('mouseover', (evt, d) => showTip(evt, `<strong>${{d[0]}}</strong><br>${{fmtNum(d[1])}} bookmarks`))
    .on('mousemove', moveTip)
    .on('mouseout', hideTip);

  g.selectAll('.bar-val').data(data).enter().append('text')
    .attr('y', d => yScale(d[0]) + yScale.bandwidth()/2)
    .attr('x', d => xScale(d[1]) + 6).attr('dy','0.35em')
    .attr('fill','#64748b').attr('font-size','11px').text(d => d[1] ? fmtNum(d[1]) : '');

  g.append('g')
    .call(d3.axisLeft(yScale))
    .call(ax => ax.select('.domain').remove())
    .call(ax => ax.selectAll('.tick line').remove())
    .call(ax => ax.selectAll('.tick text').attr('fill','#94a3b8').attr('font-size','12px'));
}}

// ============================================================
// GRAPH VIEW
// ============================================================
function renderGraph() {{
  const container = document.getElementById('graph-container');
  const W = container.offsetWidth || 900;
  const H = 600;

  const svg = d3.select('#graph-container').append('svg')
    .attr('width', W).attr('height', H);

  const g = svg.append('g');

  svg.call(d3.zoom()
    .scaleExtent([0.05, 4])
    .on('zoom', evt => g.attr('transform', evt.transform)));

  const nodes = DATA.graph.nodes.map(d => ({{...d}}));
  const links = DATA.graph.links.map(d => ({{...d}}));

  const sim = d3.forceSimulation(nodes)
    .force('link', d3.forceLink(links).id(d => d.id).distance(60).strength(0.4))
    .force('charge', d3.forceManyBody().strength(-120))
    .force('center', d3.forceCenter(W/2, H/2))
    .force('collide', d3.forceCollide(d => Math.sqrt(d.count) * 3 + 8));

  const link = g.append('g').selectAll('line')
    .data(links).enter().append('line')
    .attr('stroke','#2a2a2a').attr('stroke-width',1.5);

  const node = g.append('g').selectAll('circle')
    .data(nodes).enter().append('circle')
    .attr('r', d => Math.max(4, Math.sqrt(d.count) * 2.5))
    .attr('fill', d => d.color)
    .attr('fill-opacity', 0.85)
    .attr('stroke', d => d.color)
    .attr('stroke-width', 1.5)
    .attr('stroke-opacity', 0.4)
    .style('cursor','pointer')
    .call(d3.drag()
      .on('start', (evt, d) => {{ if (!evt.active) sim.alphaTarget(0.3).restart(); d.fx=d.x; d.fy=d.y; }})
      .on('drag',  (evt, d) => {{ d.fx=evt.x; d.fy=evt.y; }})
      .on('end',   (evt, d) => {{ if (!evt.active) sim.alphaTarget(0); d.fx=null; d.fy=null; }}))
    .on('mouseover', (evt, d) => showTip(evt, `<strong>${{d.id}}</strong><br>${{d.group}} · ${{fmtNum(d.count)}}`))
    .on('mousemove', moveTip)
    .on('mouseout', hideTip)
    .on('click', (evt, d) => window.open('https://' + d.id, '_blank'));

  sim.on('tick', () => {{
    link.attr('x1', d => d.source.x).attr('y1', d => d.source.y)
        .attr('x2', d => d.target.x).attr('y2', d => d.target.y);
    node.attr('cx', d => d.x).attr('cy', d => d.y);
  }});

  // Legend
  const cats = [...new Set(nodes.map(d => d.group))].slice(0, 14);
  const legend = document.getElementById('graph-legend');
  legend.innerHTML = cats.map(c => `
    <div class="graph-legend-item">
      <div class="graph-legend-dot" style="background:${{getColor(c)}}"></div>
      <span>${{c}}</span>
    </div>
  `).join('');
}}

// ============================================================
// SEARCH & BROWSE
// ============================================================
function renderSearch() {{
  // Build category pills
  const pills = document.getElementById('filter-pills');
  pills.innerHTML = `<button class="filter-pill active" onclick="setCategory('all', this)">All</button>` +
    DATA.categories.map(([cat]) =>
      `<button class="filter-pill" onclick="setCategory('${{cat.replace(/'/g, "\\'")}}', this)">${{cat}}</button>`
    ).join('');

  doSearch();
}}

function setCategory(cat, el) {{
  activeCategory = cat;
  searchPage = 0;
  document.querySelectorAll('.filter-pill').forEach(p => p.classList.remove('active'));
  el.classList.add('active');
  doSearch();
}}

function doSearch() {{
  const query = (document.getElementById('search-input').value || '').toLowerCase();
  let bmarks = DATA.bookmarks;

  if (activeCategory !== 'all') {{
    bmarks = bmarks.filter(b => b.c === activeCategory);
  }}

  if (query) {{
    bmarks = bmarks.filter(b =>
      (b.t && b.t.toLowerCase().includes(query)) ||
      (b.d && b.d.toLowerCase().includes(query))
    );
  }}

  filteredBookmarks = bmarks;
  searchPage = 0;
  renderBookmarkPage(true);
}}

function renderSearch() {{
  const pills = document.getElementById('filter-pills');
  pills.innerHTML = `<button class="filter-pill active" onclick="setCategory('all', this)">All</button>` +
    DATA.categories.map(([cat]) =>
      `<button class="filter-pill" onclick="setCategory('${{escapeAttr(cat)}}', this)">${{escapeHtml(cat)}}</button>`
    ).join('');

  doSearch();
}}

function escapeHtml(s) {{
  return (s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}}

function escapeAttr(s) {{
  return (s||'').replace(/'/g,"\\'");
}}

function renderSearch() {{
  const pills = document.getElementById('filter-pills');
  if (pills.children.length === 0) {{
    pills.innerHTML = `<button class="filter-pill active" onclick="setCategory('all', this)">All</button>` +
      DATA.categories.map(([cat]) =>
        `<button class="filter-pill" onclick="setCategory(this.dataset.cat, this)" data-cat="${{escapeHtml(cat)}}">${{escapeHtml(cat)}}</button>`
      ).join('');
  }}
  doSearch();
}}

function renderBookmarkPage(reset) {{
  const container = document.getElementById('search-results');
  const btn = document.getElementById('load-more-btn');
  const start = searchPage * PAGE_SIZE;
  const slice = filteredBookmarks.slice(start, start + PAGE_SIZE);

  if (reset) {{
    container.innerHTML = '';
  }}

  slice.forEach(b => {{
    const card = document.createElement('div');
    card.className = 'bookmark-card';
    const color = getColor(b.c);
    const favicon = b.d ? `https://www.google.com/s2/favicons?domain=${{b.d}}&sz=32` : '';
    card.innerHTML = `
      <div class="bookmark-card-header">
        ${{favicon ? `<img class="bookmark-favicon" src="${{favicon}}" alt="" onerror="this.style.display='none'">` : ''}}
        <div class="bookmark-title">${{escapeHtml(b.t || b.d || 'Untitled')}}</div>
      </div>
      <div class="bookmark-domain">${{escapeHtml(b.d || '')}}</div>
      <span class="bookmark-cat-pill" style="background:${{hexToRgba(color, 0.18)}};color:${{color}}">${{escapeHtml(b.c)}}</span>
    `;
    card.addEventListener('click', () => window.open(b.u, '_blank'));
    card.addEventListener('mouseenter', (evt) => schedulePreview(evt, b));
    card.addEventListener('mouseleave', cancelPreview);
    container.appendChild(card);
  }});

  searchPage++;
  const hasMore = filteredBookmarks.length > searchPage * PAGE_SIZE;
  btn.style.display = hasMore ? 'block' : 'none';
  btn.textContent = `Load more (${{filteredBookmarks.length - searchPage * PAGE_SIZE}} remaining)`;
}}

function loadMore() {{
  renderBookmarkPage(false);
}}

// ============================================================
// Microlink Preview
// ============================================================
function schedulePreview(evt, bookmark) {{
  cancelPreview();
  previewTimer = setTimeout(() => showPreview(evt, bookmark), 400);
}}

function cancelPreview() {{
  if (previewTimer) {{ clearTimeout(previewTimer); previewTimer = null; }}
  document.getElementById('preview-tooltip').classList.remove('visible');
}}

function showPreview(evt, bookmark) {{
  const tooltip = document.getElementById('preview-tooltip');
  const img = document.getElementById('preview-img');
  const titleEl = document.getElementById('preview-title');
  const urlEl = document.getElementById('preview-url');

  titleEl.textContent = bookmark.t || bookmark.d || 'Untitled';
  urlEl.textContent = bookmark.u || '';

  // Use microlink screenshot API
  const screenshotUrl = `https://api.microlink.io/?url=${{encodeURIComponent(bookmark.u)}}&screenshot=true&meta=false&embed=screenshot.url`;
  img.src = screenshotUrl;
  img.onerror = () => {{ img.style.display = 'none'; }};
  img.onload = () => {{ img.style.display = 'block'; }};

  const x = evt.clientX, y = evt.clientY;
  const vw = window.innerWidth, vh = window.innerHeight;
  const tw = 340, th = 260;
  tooltip.style.left = (x + 16 + tw > vw ? x - tw - 16 : x + 16) + 'px';
  tooltip.style.top  = (y + 16 + th > vh ? y - th - 16 : y + 16) + 'px';
  tooltip.classList.add('visible');
}}

// ============================================================
// Init
// ============================================================
window.addEventListener('DOMContentLoaded', () => {{
  renderHeader();
  renderStory();
  chartsRendered['story'] = true;
}});
</script>
</body>
</html>"""

    return html


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def print_summary(bookmarks, output_path):
    """Print a summary of what was generated."""
    total = len(bookmarks)
    if not total:
        print("⚠ No bookmarks found.")
        return

    from collections import Counter
    cat_counts = Counter(b["c"] for b in bookmarks)
    top_cat, top_count = cat_counts.most_common(1)[0]
    top_pct = top_count / total * 100

    dates = sorted(b["dt"] for b in bookmarks if b["dt"])
    date_range = f"{dates[0][:7]} → {dates[-1][:7]}" if dates else "unknown"

    other_count = cat_counts.get("Other", 0)
    other_pct = other_count / total * 100

    print(f"\n✓ Parsed {total:,} bookmarks")
    print(f"✓ Top category: {top_cat} ({top_pct:.1f}%)")
    print(f"✓ Date range: {date_range}")
    if other_pct > 5:
        print(f"✓ Other: {other_pct:.0f}% (normal — long tail of unique domains)")
    print(f"✓ Saved to: {output_path}\n")


def main():
    args = sys.argv[1:]

    # Determine input and output paths
    input_path = None
    output_path = "bookmark-explorer.html"

    if len(args) == 0:
        input_path = find_chrome_bookmarks()
        if not input_path:
            print("ERROR: Could not auto-detect Chrome bookmarks.")
            print("Please provide the path explicitly:")
            print("  python bookmark_explorer.py /path/to/Bookmarks")
            sys.exit(1)
        print(f"Found bookmarks: {input_path}")

    elif len(args) == 1:
        input_path = args[0]

    elif len(args) >= 2:
        input_path = args[0]
        output_path = args[1]

    # Validate input
    if not os.path.exists(input_path):
        print(f"ERROR: File not found: {input_path}")
        sys.exit(1)

    print(f"Parsing bookmarks...")
    bookmarks = parse_bookmarks(input_path)

    if not bookmarks:
        print("WARNING: No http bookmarks found in the file.")
        print("Make sure you're pointing to a Chrome 'Bookmarks' file (no extension).")
        sys.exit(1)

    print(f"Building data payload...")
    payload = build_payload(bookmarks)

    print(f"Generating HTML dashboard...")
    html = generate_html(payload)

    # Write output
    output_dir = os.path.dirname(output_path)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)

    print_summary(bookmarks, output_path)


if __name__ == "__main__":
    main()
