# vanessafinds-site

Source for vanessafinds.com.

- `content/` site settings, pages, and posts (`outfits/<slug>/outfit.json`, `finds/<slug>/post.json`)
- `src/build.py` builds the site into `docs/` (served by GitHub Pages once enabled)
- `tools/collage/` Content System 3 outfit collage builder (Instagram 4:5 + Pinterest 2:3)

Build: `python3 src/build.py` (set `PREVIEW=1` to include drafts)
