# Chrome Bookmark Explorer

**Turn your Chrome bookmarks into a beautiful interactive dashboard — in one command.**

![Explorer Screenshot](screenshot.png)

## What you get

A single self-contained HTML file with six interactive views:

| Tab | What it shows |
|-----|---------------|
| **Your Story** | A personal narrative of your browsing history — total bookmarks, peak month, top categories, and an animated area chart showing how your biggest interest grew over time |
| **Overview** | Donut chart by category, full category breakdown table, and a ranked bar chart of your top 30 domains |
| **Timeline** | Monthly area chart of all saves + a year-by-year bar chart so you can see exactly when you went deep on something |
| **Categories** | Horizontal bar chart of all 19+ categories, filterable by year |
| **Graph View** | Force-directed network graph of your top 100 domains, clustered by category — drag nodes, scroll to zoom |
| **Search & Browse** | Full-text search with category filter pills, circular favicons, and a live screenshot preview on hover (via Microlink) |

---

## Quick start

```bash
git clone https://github.com/yourusername/chrome-bookmark-explorer.git
cd chrome-bookmark-explorer
python bookmark_explorer.py
open bookmark-explorer.html
```

Chrome bookmarks are auto-detected. On macOS they live at:
`~/Library/Application Support/Google/Chrome/Default/Bookmarks`

**Explicit path:**
```bash
python bookmark_explorer.py /path/to/Bookmarks
```

**Custom output file:**
```bash
python bookmark_explorer.py ~/Bookmarks my-dashboard.html
```

**Requirements:** Python 3.7+ — zero external packages needed. Just stdlib.

---

## How it works

1. **Parses** Chrome's native `Bookmarks` JSON file (the nested folder tree with `children`, `type`, `name`, `url`, `date_added` fields)
2. **Decodes** Chrome's microsecond timestamps (epoch: 1601-01-01) into real dates
3. **Classifies** each bookmark into one of 19 named categories using a domain + keyword rules engine (first match wins, falls back to "Other")
4. **Generates** a self-contained HTML file — all D3 charts, CSS, and data embedded inline, no server needed

Categories include: AI Tools, Dev/Code, Marketing/Sales, No-Code/Builders, Video AI, Image/Design AI, Voice/Audio AI, Learning/Education, Finance/Investing, Design/UI, Productivity, Social, SaaS Tools, Health/Wellness, Real Estate, News/Community, Video/Media, GHL/Agency, Reference, and more.

---

## Example output

```
✓ Parsed 1,043 bookmarks
✓ Top category: AI Tools (24.1%)
✓ Date range: Oct 2023 → Apr 2026
✓ Other: 26% (normal — long tail of unique domains)
✓ Saved to: bookmark-explorer.html
```

---

## Privacy

Everything runs **100% locally** on your machine.

- No data is uploaded anywhere
- No API keys required
- No analytics or tracking in the generated HTML
- The Microlink screenshot preview (hover in Search tab) makes client-side requests from your browser — disable it by removing the `showPreview` function if you prefer

---

## Supported browsers

The script auto-detects bookmarks for:

- Google Chrome
- Brave Browser
- Microsoft Edge
- Chromium

All four use the same bookmarks format.

---

## Contributing

Pull requests are welcome. Some ideas:

- Export to CSV or JSON
- Support Firefox bookmarks (different format)
- Add more categories to the rules engine
- Improve the "Other" catch-all with better heuristics
- Dark/light theme toggle in the generated HTML

To contribute:

1. Fork the repo
2. Create a branch: `git checkout -b feature/your-idea`
3. Make your changes
4. Open a pull request

Please keep the zero-dependency philosophy — the script should run with `python bookmark_explorer.py` and nothing else.

---

## License

MIT — use it, fork it, build on it.

---

*Built with [Claude Code](https://claude.ai/code). Want to build tools like this? Check out [Coder1 IDE](https://coder1.com) — the agentic IDE for Claude Code users.*
