# SYNTHKISS


## 2026-11-22: Shoreline Face Swap integration (Preview only)

**PR #3 / branch \`feature/shoreline-face-swap\`** adds a server-side Face Swap implementation, the dedicated \`face-swap-pilot.html\` quote → confirmation → status → private MP4 flow, Cloudflare Pages Functions, separate D1/R2 bindings, and automated security tests. It reuses \`provider/spicy.mjs\` from the earlier Nov 10–11 authenticated provider-check branch.

**Not live or paid-tested:** Cloudflare D1, R2 and the identity-signing secret still need to be configured in Preview. Real customer identity verification is not connected. No customer face image is sent to SpicyAPI until valid verified adult authorization matching the precise photo is supplied. Unverified public generation must remain blocked.

Full deployment and verification instructions: [FACE-SWAP-PILOT.md](FACE-SWAP-PILOT.md). Do not merge the draft pull request until the verified private pilot passes and the public identity/billing/deletion workflow is ready.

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