# v0.6 — interactive STEM laboratories

Four local browser simulations, mapped to existing Senior One notes: PHY-01 (density), PHY-04 (states of matter), PHY-08 (plane mirror reflection), MAT-12 (linear equations). No new dependencies, AI calls or backend routes. Tutor recommendation is based on the first retrieved source, not an autonomous agent. Library cards also link to their matching lab. Returning to the tutor fills a question for review rather than submitting it automatically.

## Verification
From `frontend`, run `node --test tests/stem-lab.test.mjs`, then `npm.cmd run build` on Windows. Start the local app and manually check all four labs, prediction feedback, reset/pause controls, tutor links and narrow viewport. Disconnect internet and stop FastAPI/Ollama while leaving the frontend server running: the simulations should still work, but tutor and library requests require the backend. The lab does not require curriculum data to load.

Density uses the idealized floating volume fraction rho_object/rho_liquid, clipped to 100%; neutral buoyancy assumes uniform liquid. The particle visualization is qualitative, not molecular dynamics or a temperature-calibrated phase-change model. Plane mirror rays use angles from the normal. The graph shows linear functions only. The source mapping is not NCDC endorsement; teacher review pending. No translation changes in this release.
