# Kri311 profile · setup and handover

## Publish the profile

1. Use the public repository **Kri311/Kri311**. If it already has a profile, make a branch, copy these files into it, preview the changes and merge when ready. Include the hidden `.github/workflows/profile.yml` directory. Keep `README.md`, `Kri311.md`, `scripts/`, `assets/` and `data/` at the repository root. The two original design SVGs are optional for deployment. GitHub displays the root README of the public repository named after the account. [GitHub profile README requirements](https://docs.github.com/en/account-and-profile/how-tos/profile-customization/managing-your-profile-readme)
2. Edit **data/config.json**. Enter the exact public Duolingo and LeetCode usernames. Confirm the Monkeytype handle `Sr1Kr1shna`. The terminal uses 11 March 2007 at 10:01 PM in India as its uptime origin. Change the UTC offset there if the intended timezone differs. Review the published biography and project descriptions in the preview. Meiporul uses your supplied repository URL. Visitors need access until you make the repository public.
3. For private typing results, create an active **ApeKey** in your Monkeytype account settings. In the GitHub repository, open **Settings → Secrets and variables → Actions → New repository secret**, name it **MONKEYTYPE_APE_KEY**, and paste the raw key. The collector supplies the authorization prefix. Only the latest test’s display fields and the observed best are saved. [Monkeytype API](https://api.monkeytype.com/docs/)
4. Enable GitHub Actions and allow this workflow to write repository contents. Its job requests `contents: write` and receives the built-in `GITHUB_TOKEN`. The default branch must accept pushes from the workflow for automatic publication. If your branch rules require reviewed PRs, keep those rules and use the local render-and-PR path below until you adapt the publishing step. [GitHub workflow token permissions](https://docs.github.com/en/actions/security-for-github-actions/security-guides/automatic-token-authentication)
5. On the default branch, open **Actions → Refresh profile → Run workflow**. Inspect **Fetch data and render** for each service’s result. Open the bot commit, check the image changes and the timestamps, then visit the public profile. The profile can display immediately from the included assets while you connect the remaining accounts.

## What was built

The layout follows `kri311.svg` and the annotations in the supplied `kri311-defined.svg`. A single terminal plays the command and reveals the hand artwork and biography within five seconds. Uptime advances at generation time. The block cursor fades every second. Each featured project is a linked Inter SVG with a semibold name, regular description, and an arrow. A compact version wraps the copy for phones. The Markdown includes descriptive alt text for each link. The tech stack uses the supplied art in equal-sized cells across five aligned rows. Two pairs of equal-height cards complete the layout. The problem card reveals its rows within 2.5 seconds. Flame sprites animate locally and a reduced-motion setting displays the final state.

The contribution surface uses real calendar days along the week and weekday axes. A muted green net marks the zero plane. Brighter crossing strands connect adjacent daily observations, rising at higher counts and returning to the plane on zero-count days. The heading counts GitHub contributions, which also include eligible non-commit activity. Clicking the card opens the default-branch history of the most recent indexed public repository in which the user authored a commit. Its branch count includes all authors. The initial terrain comes from the public contribution calendar read on 12 December 2026. The initial Monkeytype level is calculated from 18,449 public XP. Private and unconfigured metrics start as dashes. [GitHub contributions](https://docs.github.com/en/account-and-profile/setting-up-and-managing-your-github-profile/managing-contribution-settings-on-your-profile/viewing-contributions-on-your-profile) · [Monkeytype level calculation](https://github.com/monkeytypegame/monkeytype/blob/master/frontend/src/ts/utils/levels.ts)

### Typography and dividers

Both terminal title bars use Inter Semibold (600). Terminal output uses JetBrains Mono Regular (400), with Semibold (600) for green headings and repository names. The reference SVGs store lettering as paths, so these are visual weight matches. Each generated image embeds its required font faces. Keep the subset WOFF files and licenses in `assets/source/fonts/`. The refresh job reads these local files using Python’s standard library.

Four slim horizontal rules follow the positions in the layout reference. Two matching vertical rules separate the activity columns above and below the middle horizontal rule. Edit `assets/divider.svg` and `assets/divider-vertical.svg` to adjust their stroke or color.

## Data sources and refresh behavior

| Card | Source and credentials | Published fields and limits |
| --- | --- | --- |
| GitHub | Built-in workflow token. GraphQL contribution calendar, REST commit search, GraphQL default-branch history | Rolling calendar total and terrain, last indexed authored commit, repository and branch commit count. Search indexing can lag a push. |
| LeetCode | Public username. Website GraphQL queries for accepted submissions, question metadata and user calendar | Latest accepted problem, difficulty and current calendar-year streak. The owner snapshot below supports pending or failed attempts, per-problem counts and all-time longest streak. |
| NeetCode | Owner-provided snapshot | Latest attempted problem, difficulty, status, attempt count and longest streak. An account-side exporter or manual update is required. |
| Duolingo | Public username. Website user endpoint under `/2017-06-30/users` | English and Chinese course scores when returned, otherwise explicitly labeled XP, plus the current day streak. Public course responses can omit scores. |
| Monkeytype profile | Public username, queried every six hours | XP converted to the displayed account level. |
| Monkeytype test | Secret ApeKey for the same account, `/results/last` | WPM, accuracy, language, mode and test length. The ring keeps the fastest test observed since setup, using higher accuracy to break a tie. Tests between polls can be missed. |
| Monkeytype presence | Owner snapshot with `online` and `seen` | Online or offline at the sampled time. On regeneration a sample older than five minutes shows “Presence unknown”. An opened README can retain an older image. |

The workflow requests a run every five minutes. Scheduled jobs can start late and GitHub caches rendered images. A five-second service-to-profile latency cannot be guaranteed. Cursor, text and flame animation run in the viewer between refreshes. The daily Duolingo streak and LeetCode year streak are read alongside other fields on the service poll. These two website APIs can change or restrict access. When a request fails, its cached reading retains its original timestamp and the workflow logs a warning. A green workflow with warnings can therefore contain an older card. [GitHub schedule behavior](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule) · [Monkeytype endpoints and limits](https://api.monkeytype.com/docs/)

## Supply missing activity

For a manual update, edit `data/supplement.json` with an object keyed by service and push it to the default branch. For automatic updates, configure an owner-controlled exporter to send a **repository_dispatch** event named `profile-activity` whenever it records an attempt, a completed problem, or a presence change. The importer accepts only the small display schema below. This repository includes the receiving workflow. You must connect the sender to your activity source. A browser-presence sender should report only opt-in changes and send periodic fresh samples while active.

For example, from an authenticated GitHub CLI on your own machine, replace the sample values with a real activity and run the following in Bash or Zsh. The timestamp is Unix seconds in UTC. The CLI identity needs contents-write access to this repository. For an external exporter, store its repository-scoped token on the sender. [Repository dispatch API](https://docs.github.com/en/rest/repos/repos#create-a-repository-dispatch-event)

```sh
gh api repos/Kri311/Kri311/dispatches --input - <<JSON
{
  "event_type": "profile-activity",
  "client_payload": {
    "service": "neetcode",
    "snapshot": {
      "checked": $(date +%s),
      "problem": "1. Two Sum",
      "difficulty": "Easy",
      "status": "Accepted",
      "attempts": 2,
      "longest": 7
    }
  }
}
JSON
```

Use the same fields for `leetcode`. Supply the complete snapshot each time. A newer public accepted submission takes precedence over an older LeetCode snapshot. For `monkeytype`, send `checked`, the boolean `online`, and the Unix-seconds integer `seen`. An optional integer `level` overrides the computed level. For manual edits, place the contents of `snapshot` under its service key, for example `{"neetcode": {"checked": 1797062400, "problem": "1. Two Sum", "status": "Accepted"}}`. All data files and displayed metrics are public. Keep cookies, keys, raw exports and tokens in the originating application or GitHub Secrets.

## Maintain or extend the profile

- Edit **Kri311.md** for link destinations, alt text and section order. Edit `project_assets()` in **scripts/profile.py** for project names and descriptions. The generator writes **README.md** from it and resolves the latest commit-history link.
- Replace the PNGs under **assets/source/** to change the original artwork. The generator embeds them inside the SVGs, so rendering needs no external image host. To add a technology, add its PNG and its name to the appropriate row of `stack()` in **scripts/profile.py** and update the Markdown alt text.
- For another service, add a collector in **scripts/collect.py**, retain just the public display fields, register its interval in `refresh()`, then add the renderer and an image reference in **Kri311.md**. Put credentials in Actions secrets and map them only to the fetch step. Commit the changed source and generated preview.
- If switching accounts, clear that service’s entry in **data/state.json** and **data/supplement.json** so its old results and records do not carry over. To disable a service and remove an existing reading, remove its configuration or secret and clear its cached entry.

## Local build and verification

Python 3.10 or newer and its standard library are sufficient. Git is needed to publish. The GitHub CLI is optional. From the repository root run:

```sh
python3 scripts/profile.py
python3 scripts/profile.py --fetch
```

The first command renders from the saved readings, completely offline. The second fetches configured sources when due. Local GitHub collection needs a `GITHUB_TOKEN` environment variable with access to public data. Monkeytype test collection uses `MONKEYTYPE_APE_KEY`. Supply secrets through the shell environment or a secret manager. For a reviewed release, commit the generated README, SVGs and updated public state on a branch and open a PR.

Open **assets/terminal.svg** in a browser and reload it to replay the introduction. Enable reduced motion in the OS to check the static presentation. Open the rendered README to verify both card rows and click the contribution card. After a test or submission, compare the card’s reading with the service and review the next workflow log. A 401/403 on Monkeytype calls indicates an authorization or access problem. A 429 means the service limited requests. If an old image remains, check the underlying SVG and its commit first, then check its timestamp and the workflow log.

Local verification covered rendering from saved data, the contribution terrain and aligned icon grid, references from Markdown, and representative activity updates. Publication, your private Monkeytype result, your Duolingo and LeetCode handles, and an actual owner-export event still need verification in your repository.
