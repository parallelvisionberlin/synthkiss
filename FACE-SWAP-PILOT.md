# Shoreline Video Face Swap: isolated Preview pilot

## Implementation state

The code provides a genuine server-side generation pipeline, but it **does not by itself make the service live**. It is designed to fail closed without separate Synthkiss infrastructure.

- Playable owner-supplied Shoreline MP4 at Home, Image to Video and the dedicated pilot page.
- \`/face-swap-pilot.html\`: portrait selection, verified-identity proof, **free quote**, explicit **maximum USD** confirmation, one paid submission, status polling, private video download.
- \`/api/face-swap/config\`, \`quote\`, \`confirm\`, \`status\` and \`result\`: Cloudflare Pages Functions, using the earlier validated SpicyAPI transport.
- Exact model: \`spicyapi/face-swap-video-v1/video-edit\`; locked video template, no arbitrary user video URL.
- Quoted submission cannot proceed unless a trusted verifier signed an HMAC proof of **adult age, real identity match to exact uploaded face bytes, and informed consent**.
- Maximum quote **$2.00 per job** and server-level maximum budget **$3.00/day**. A job permanently moves to submitting before contacting SpicyAPI; lost responses are **not automatically retried**.
- Cloudflare D1 records job ownership and settlement. Results are copied to **private R2**; the browser only retrieves them by private job token. No provider keys are included in browser code.
- Existing PV LAB resources and credentials are not used.

## Step 1: Cloudflare Preview configuration (required, not performed in GitHub)

Use **the existing** Cloudflare Pages project \`synthkiss\`, not a new site. Add **Preview environment only** bindings:

1. Create a distinct D1 database (e.g. \`synthkiss-preview-db\`). Apply \`schema/0001-face-swap.sql\` to it once. Bind it as \`SYNTHKISS_DB\` in the Pages Preview environment.
2. Create a private R2 bucket (e.g. \`synthkiss-preview-results\`). Bind it as \`SYNTHKISS_RESULTS\`. Set an R2 lifecycle policy to delete source outputs after an approved retention period; never make the bucket public.
3. Confirm the previously configured **Preview** secret \`SYNTHKISS_SPICY_API_KEY\` still exists. Do not move or expose it.
4. Generate a separate random signing secret and store it in Pages Preview as \`SYNTHKISS_IDENTITY_HMAC_SECRET\` (at least 32 characters). Store a private local copy only for trusted manual verification during the pilot.
5. Deploy the feature branch as a Pages **Preview**. Do not merge into \`main\` until legal/privacy review, billing and customer-auth systems are complete.
6. \`GET /api/face-swap/config\` must return \`ready:true\` once all four bindings are configured. It does not confirm paid model availability or a successful generation.

Cloudflare may require another Preview deployment after adding bindings. The provider does not receive an image until the verification proof is accepted.

## Step 2: controlled operator-verified trial

Only a trained owner/operator may issue a temporary identity proof, **after checking official adult ID, live selfie and matching the exact reference photo**. Do not issue one merely because somebody checked a box or says the picture is theirs.

Use the private signer outside GitHub and Cloudflare:

\`\`\`sh
SYNTHKISS_IDENTITY_HMAC_SECRET='(your private Preview secret)' \
  node scripts/issue-identity-proof.mjs verified-adult-01 ./reference.jpg --verified-in-person
\`\`\`

The printed token is bound to the exact file's SHA-256 and expires in 15 minutes. Never commit, email or expose that token publicly. Paste it into the pilot form, select **that same photograph**, and confirm consent.

\`Check exact price\` uploads the image to SpicyAPI only after verifying the token, checks the quote and stores the quote record in D1. Quoting does not charge or reserve the model task itself; uploaded source photos remain subject to the provider's retention policy. \`Confirm and generate\` requires the exact displayed maximum and is the only paid action. Check your SpicyAPI transaction ledger and private result, not just the frontend status.

## Unresolved before PUBLIC self-service

- Implement a real third-party identity provider for age, liveness, and face match. Its trusted backend must issue a short-lived proof binding the **exact reference-photo hash**; **do not** let the browser sign proofs or enable a public issuer endpoint.
- Add customer accounts/session authorization, independent Stripe billing, webhook reconciliation, fraud/rate policies and formal deletion/export workflow.
- Check provider business terms and region restrictions for adult content and synthetic likeness, and the actual effective quote for Shoreline.
- Complete accessibility and real-browser testing on desktop/mobile; verify Cloudflare Preview deployment and one owner-approved paid job with $10 balance ceiling.
- Review code and provider logs for duplicate jobs, R2 delivery failures and the fate of any uncertain submission.

## Operational safety

- \`submission_unknown\`: do **not** click Generate again; inspect SpicyAPI logs to reconcile.
- A provider URL is copied into R2 only if it has an approved trusted hostname. If delivery fails, status reports \`delivery_pending\` and a subsequent status request retries delivery without submitting another paid task.
- The daily budget table holds a reservation for unknown submissions until reconciled; this is deliberate to prevent accidental overspend.
- A downloaded result is personal data. D1 and R2 deletion policies must be enforced before production.
- This is a **face-only replacement**: hair, body, movement, scene and camera are inherited from the source video. Full character replacement is a separate, more expensive workflow.
