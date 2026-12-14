# GHOST landing page

A responsive, dependency-free landing page. Original SVG hand artwork and a Canvas particle orb, a scroll-driven assembly illustration, accessible concept-film dialog, development CTA and FAQ.

## Run locally

From the repository root:

```powershell
python -m http.server 4173 --directory website
```

Open http://localhost:4173. No build step or package installation is needed. Deploy the contents of `website/` to any static host; all asset paths are relative.

## Content and motion

- The CTA links to the public project. Replace it with a verified release URL when a public Android app is available.
- The film and interactive lesson are explicitly identified as concept illustrations.
- No analytics, cookies, signup backend or external font requests.
- System reduced-motion preferences disable continuous motion and sticky scrolling. Visitors can also pause the hero orb.
- Mobile uses three direct stage selectors instead of a long pinned section.
- The film opens only when requested and stops on close, including Escape.

Visual direction and palette: [DESIGN.md](DESIGN.md).
