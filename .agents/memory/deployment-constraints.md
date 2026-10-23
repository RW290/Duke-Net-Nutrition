---
name: Deployment constraints
description: Explicit Autoscale tradeoff and Replit Python packaging quirk.
---

Keep Autoscale unless the user requests a change, despite ephemeral SQLite storage and unreliable in-process weekly scheduling.

**Why:** The user explicitly selected switching anyway after both risks were explained.

**How to apply:** Do not silently restore Reserved VM or migrate storage or scheduling while fixing publishing.

Replit's pip executable can disable user-site packages even when the interactive Python interpreter enables them.

**Why:** A publish failed during dependency installation with "User site-packages are disabled for this Python"; the pip executable wrapper explicitly set PYTHONNOUSERSITE.

**How to apply:** Inspect the actual pip executable wrapper rather than relying only on Python's site.ENABLE_USER_SITE. Shared environment settings passed locally but did not reach the publishing dependency-install stage. The wrapper also skips user-level pip configuration when user-site packages are disabled. Bootstrapping a project-local pip entry point avoided that wrapper and passed the dependency dry run with the shared overrides removed. A subsequent publish still needs confirmation; do not claim the publishing issue is resolved from a workspace-only check.
