# ROC Pinterest RSS Feeds

Regenerates eight board-specific Pinterest RSS 2.0 feeds from Fourthwall's
live merchant feed for Rally Off Court, so Pinterest can auto-publish
product Pins to the matching boards.

- Source feed: `https://rallyoffcourt.com/.well-known/merchant-center/rss.xml`
- Generator: `generate_feeds.py` (Python 3, standard library only)
- Routing/copy config: `roc-pinterest-config.json`
- Output: `feeds/*.xml` + `audit.json` (run report: routed, skipped,
  excluded, unclassified)
- Refresh: GitHub Actions, daily + on generator/config changes
  (`.github/workflows/update-roc-pinterest-feeds.yml`)

Design: July 22, 2026 system preserved in Notion ("Pinterest RSS
Auto-Publishing System"). The generator and config were rebuilt
Dec 31, 2026 from that documented spec because the original Notion
attachments could not be extracted through the connector; behavior
follows the spec (claimed-domain links only, Flag Colors duplicates
excluded from the evergreen layer, stable GUIDs, 8-item cap per board).

## Feed URLs (once GitHub Pages is enabled on this repo, main / root)

Base: `https://laurenbush305.github.io/rallyoffcourt/roc-pinterest-feeds/feeds/`

| Board | File |
|---|---|
| Pickleball Outfits & Style | `pickleball-outfits-style.xml` |
| Women's Pickleball Apparel | `womens-pickleball-apparel.xml` |
| Life Beyond Play | `life-beyond-play.xml` |
| Pickleball Gifts She'll Actually Want | `pickleball-gifts-shell-actually-want.xml` |
| The Pickleball Bag Edit | `the-pickleball-bag-edit.xml` |
| Post-Pickleball Coffee | `post-pickleball-coffee.xml` |
| Pickleball Accessories & Finds | `pickleball-accessories-finds.xml` |
| Weekend Pickleball Plans | `weekend-pickleball-plans.xml` |

## Remaining go-live steps

1. Enable GitHub Pages for this repo (Settings → Pages → deploy from
   branch `main`, folder `/ (root)`).
2. Confirm the eight feed URLs above load as XML.
3. In Pinterest (business account, rallyoffcourt.com claimed):
   Settings → Claim → RSS feeds: connect each feed URL to its board.
4. Verify the first Pins appear on the boards / Created tab with
   product-page destinations.
