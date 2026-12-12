# RunAtlas AI — release acceptance gates

## Candidate scope and decision

Proposed first expanded local beta: v0.1.0-beta.1. Keep the historical estimator version 0.1.1 and the existing migration head. No tag, registry publication, hosted deployment, or model qualification is performed by this document.

The release target is a reproducible local educational and analytical tool, not an empirically verified performance service. All output remains experimental. Ship incomplete integrations only as clearly separated previews; do not claim completion of the public benchmark roadmap.

| Gate | Evidence / action |
| --- | --- |
| Existing core software | CI passed at eb056295465ffab9671d5edf94dab7112a938faf, run 49024921568; exact final commit must pass again |
| Academy and capability map | CI jobs passed at ab63ff8ac0c0e9ac95a38397c919c793051d0a81; final candidate rerun required |
| Metadata explorer | Previous formatting issue resolved; CI passed at 637fea24b4a9e3d9cd33fbbad7e0b82cd9f6038b (run 49026482893). Recheck final head. |
| Installation | Locked dependency install, migration, build, browser suite, SDK non-editable installation; new clean-local-install CI job invokes the documented setup helper and production browser suite on a fresh runner; verify its result; independent human acceptance remains recommended |
| Hardware discovery | Coarse OS/architecture/RAM; new cross-platform runner smoke; no GPU qualification, Windows/macOS graphics incomplete |
| MCP | Isolated local stdio preview smoke with pinned direct SDK; transitive lock and review required before treating as a supported distribution |
| Security | Local loopback binding, bounded requests, explicit provenance, no automatic upload; new dependency-audit CI job audits locked npm production and Python runtime dependencies; verify results, license and private reporting settings before publication. Administrative alert settings require maintainer access. |
| User acceptance | Follow LOCAL_BETA.md on a fresh machine; record SHA, environment and synthetic tests |
| Merge | Review full PR, required checks green for exact head, resolve conflicts; no forced merge |
| Publication | Maintainer authorization for chosen tag/release; verify clean installation from exact tag and disclose all limits |

## Post-beta gates (not waived)

- Real CPU qualification: resolve the M2.2 producer-counter mismatch and complete the existing explicit approval protocol with actual runtime/model/hardware evidence.
- GPU/runtime expansion: qualify each supported backend/device/driver and workload separately. Shared memory and multi-GPU are not currently modeled.
- Model discovery: live metadata and license/artifact validation; no automatic downloads.
- Benchmark explorer: validated, consent-bound report ingestion, quarantine, retention and publication; no public data before approval. The local explorer now exposes ephemeral report counts; these are not an empirical dataset.
- Performance and price-to-performance: comparable qualified workloads, independent holdouts, error analysis, calibration and transparent price observations.
- Public deployment: authentication, authorization, tenancy, quotas, data deletion/retention, service security and operations review. Never expose the current local endpoints publicly.

## Release procedure

1. Review the full change set, verify final CI and perform the documented local acceptance test.
2. Record exact commit SHA, CI URLs, environment, test results and known limitations. A clean runner is installation evidence, not independent human usability feedback. Do not reuse a historical green check as final evidence.
3. Merge through the repository's review process. Verify the merged SHA and main CI.
4. With maintainer authorization create the beta tag and prerelease, using the reviewed release notes; do not publish Python packages or benchmark data automatically.
5. Invite feedback using synthetic examples first; never solicit sensitive data or imply verified performance.

Rollback means returning to a previous reviewed application version with a compatible database schema after backup. Do not destroy volumes or rewrite history to recover from an error.
