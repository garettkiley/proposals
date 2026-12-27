# Royal Authority Games proposals

Branded GitHub Pages copies of selected licensor pitch decks for:

`https://proposal.royalauthoritygames.com/`

| Path | Source published site |
| --- | --- |
| `/terraria/` | https://garettkiley.github.io/terraria-tcg-pitch-deck/ |
| `/valheim/` | https://garettkiley.github.io/valheim-tcg-pitch-deck/ |
| `/slay-the-spire/` | https://garettkiley.github.io/slay-the-spire-tcg-pitch-deck/ |
| `/neon-odyssey/` | https://garettkiley.github.io/neon-odyssey-tcg-pitch-deck/ |

The original GitHub Pages URLs stay unchanged. This repository only copies the currently published files, then rewrites sharing and asset URLs to the branded domain.

The site root is a neutral not-found page and does not list the decks.

## Keep copies in sync

Source decks are still edited in their original repositories. This site does not change those repositories or their hosting.

`.github/workflows/sync-decks.yml` refreshes the copies:

- hourly, and on manual **Run workflow**
- clones each source repo's GitHub Pages branch
- copies published site files and assets
- rewrites `garettkiley.github.io/...` deck URLs to `https://proposal.royalauthoritygames.com/<deck>/`
- commits back to `main` only when something changed

### Permissions

The workflow needs:

- **Read** access to the public source repositories and their published Pages sites. No extra token is required while those repos stay public.
- **`contents: write`** on `garettkiley/proposals` so the default `GITHUB_TOKEN` can commit synced files. In **Settings → Actions → General**, workflow permissions must allow read and write.
- If a source repository later becomes private, add a fine-grained token with **Contents: Read** on that source repo and store it as an Actions secret, then update the sync script to use it.

The workflow never pushes to the original deck repositories.

Manual local refresh:

```bash
python3 scripts/sync_decks.py
```

## Tests

Automated checks start a local server, open each deck at desktop `1440x900` and mobile `390x844`, and **block every request to the visit-tracking endpoint** so tests cannot create visitor records.

```bash
pip install playwright pillow
python -m playwright install chromium
python tests/test_site.py
```

## Custom domain

This repo includes a `CNAME` file for `proposal.royalauthoritygames.com`.

To publish:

1. Merge this branch to `main`.
2. In **Settings → Pages**, set the source to **Deploy from a branch**: `main` / `/ (root)`.
3. Confirm the custom domain is `proposal.royalauthoritygames.com`.
4. In Squarespace DNS, add a **CNAME** record: host `proposal` → `garettkiley.github.io`.
5. After DNS resolves, enable **Enforce HTTPS** in GitHub Pages.

Do not change DNS from this repository. Original `github.io` links, including Terraria, continue to work.
