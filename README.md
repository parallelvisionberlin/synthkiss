# SYNTHKISS

The public entry page is `index.html`. Its seven original photographs live in `assets/cover/`. Start creating opens `studio.html#inspiration`. Existing studio links using a fragment at the root also open the corresponding studio view.

## 2026-11-23: Published video templates
- Film 001: **Shoreline**, owner-supplied five-second MP4; kept unchanged.
- Film 002: **Altitude**, owner-supplied five-second 560×752 H.264 MP4 of a woman in an aircraft cabin, uploaded to a dedicated fal public media URL and added to the live-branch Home and Image to Video gallery.
- Both cards open the same dynamic video preview / local-photo preparation dialog. No paid face swap is enabled in production; the identity-gated Face Swap implementation remains a separate draft PR (#3).
- Main source update: `f35fa65631b168707626812f2fe42b85be544627`. JavaScript syntax and archive/navigation invariants checked at edit time. Live Cloudflare deployment has not been independently confirmed.

Independent template-first AI marketplace prototype.

## Current project checkpoint: 2026-11-11
- Owner approved publishing the minimal workspace to synthkiss.com.
- Production candidate: `index.html`, `assets/kiss.svg`, `prototype.html` and this README.
- Approved design: warm ivory background, left menu, kiss symbol and centered SYNTHKISS wordmark.
- Five sections: Home, Image, Image to Video, Video to Video, Extend Video.
- Home has an intentionally empty template area for the owner's upcoming templates.
- Hash navigation and mobile collapsible menu are implemented.
- Local browser verification passed on desktop and at 454 CSS px: section navigation, menu open/close, selected state, no horizontal overflow.
- Generation sections state that generation is not available yet.
- Original searchable 12-template demo is preserved at `prototype.html`; visuals are CSS placeholders.
- No accounts, payments, analytics or server uploads are enabled.
- Separate provider-check Preview has verified catalog access for nine SpicyAPI routes. This does not enable generation on production.
- Provider code and Preview secrets remain outside this production release.
- Verified live commit: `d2195f69aece450bd3e3d68827a31f2ea7093f68` on 2026-11-11.
- Cloudflare deployment `a9724d54-0e67-42b5-9faf-ccc6e7af09a7` succeeded.
- Live browser at https://synthkiss.com verified Home and all four generation-section links.
- Screenshot evidence: `/workspace/shared/synthkiss-live-workspace.png`.
- Current live layout is verified; generation is still unfinished.
- PV LAB credentials, resources and customer data are not used.
- Next: populate approved templates and build the real generation flow in a separate Preview.
- Before further production/domain/DNS changes obtain explicit owner approval. Paid jobs require an approved quote and spending ceiling.

## Source architecture
PV LAB was inspected for conceptual reuse only:
- Existing site: `parallelvisionberlin/parallelvisionberlin.github.io/lab/`
- Existing Worker: `lab-worker/worker.mjs`
- Existing billing logic: `lab-worker/customer-billing.mjs`
- Existing Cloudflare bindings: D1 and R2 in `lab-worker/wrangler.toml`

Do not copy PV LAB production credentials, database IDs, media buckets, billing customer records, or existing authentication into this project. Synthkiss needs separate backend resources and customer records. Review PV LAB payment and recovery edge cases before reusing implementation patterns.

## Existing Cloudflare Pages deployment
Continue using the existing `synthkiss` Pages project connected to `parallelvisionberlin/synthkiss`.
Production branch: `main`. Automatic deployment is enabled.
Build framework: None; build command: empty; output directory: `/`.
Live URLs: https://synthkiss.com and https://synthkiss.pages.dev.
Do not recreate the project or modify PV LAB routing/bindings.

## Before customer launch
- Replace placeholder visuals with approved, licensed template outputs.
- Build standalone Worker, D1, private R2 and auth.
- Add explicit generation confirmation, cost controls, paid generation reconciliation, and server-side safety checks.
- Configure independent Stripe checkout and signed/idempotent webhooks.
- Add privacy, terms, deletion, identity protections, and provider policy review.
- Test actual mobile flows, purchase return, failed generation, duplicate events and refunds.

## Security
The repository was created as **public**. Never commit keys, API tokens, customer data, or private PV LAB information.