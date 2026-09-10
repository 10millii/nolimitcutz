# 0001 · Django templates over a separate API and single page frontend

**Date.** 2026-09-10
**Status.** Decided

**Context.** I have one semester, one developer, and a product whose interactivity amounts to a slot picker. The obvious alternative was a Django or FastAPI REST backend with a React client.

**Decision.** One Django project, server rendered templates, HTMX for the parts of the booking page that need to update without a reload.

**Why not the alternative.** A split stack doubles the codebase, the deploy target, and the number of places state can disagree with itself, in exchange for interactivity this product barely needs. It also makes an agent harder to direct, because every feature lands in two places.

**What would change my mind.** If the booking page turns out to need genuinely complex client state, or if the product grows a second client such as a native app that needs a real API.
