# Controlled portal projection
The site's source register may read only data/portal/kilderegister.json,
not raw source responses, data/kilderegister.json, or private diagnostics.
The projection is an eight-field reference index derived from the reviewed
register. The snapshot date is the most recent source review date; the source
blob SHA is provenance, not a signature. The feed contains no measurements,
station coordinates, legal conclusions, research extracts or new approvals.

## Manual update after reviewing source changes
1. Update the register, license, diagnostic and update-status manifests together.
2. Run python -m scripts.processors.build_portal_feed
3. Run python -m scripts.processors.build_portal_feed --check
4. Run python -m unittest discover -s tests
5. Review the generated diff and commit the metadata projection together with
   the reviewed input changes. Do not copy private candidate files into this
   repository. A new approved environmental product requires a separate gate.

No network collection, scheduled jobs, or website publishing are enabled by this
procedure. The frontend polls no provider API and has no GitHub credentials.
At entry, the private draft can request the public projection directly from the
raw GitHub endpoint; fail-closed validation rejects unexpected fields/new approval
scopes and falls back to an explicitly dated local reference snapshot if needed.
The fallback is not current environmental information. A change to this schema,
source count or identities requires explicit frontend review.
