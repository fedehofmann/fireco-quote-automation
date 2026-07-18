# FireCo Quote Automation - Candidate Exercise

You are helping Fluency Labs evaluate a possible first automation wedge for **FireCo**, a regional fire-safety services company.

FireCo receives quote requests for extinguishers and signage through its CRM. Today, operations staff manually review each request, decide whether it is simple enough to quote, collect missing information, calculate the quote lines, and prepare a quote for commercial review.

FireCo wants a first version that handles simple requests faster, without removing commercial approval.

## Your Task

Build a rough demo and write a short proposal for a first automation wedge.

Timebox the work to **2-3 hours maximum**. Please do not spend more than that. We are not looking for production polish. We care about how you understand the workflow, scope the first version, use AI tools, and explain tradeoffs.

## Inputs

You have:

- `source-excerpt.md` - anonymized discovery/process notes.
- `transcript-excerpt.md` - short conversation-style excerpt from the discovery.
- `assets/crm_requests/request_*.json` - nine CRM requests covering cases that may be quote-ready, missing information, or require manual review.
- `assets/pricing_table.csv` - synthetic material codes and prices by region.

The most important field in each CRM payload is `request.comments`. Treat it as the main source of truth for the business facts that drive routing and quoting, including surface area, floor count, elevator presence, exact equipment counts, missing data, and exclusion signals. Other structured fields are CRM context, but the exercise is mainly about extracting useful structure from messy comments.

You may build in any stack. A CLI, notebook, small web app, script, Streamlit app, or lightweight React/FastAPI prototype are all acceptable.

## AI Tools and LLM Access

Use whatever AI coding tools you already use day-to-day. Cursor, Claude Code, Codex, GitHub Copilot, Windsurf, and similar tools are all welcome - we encourage it. If you do not have a paid plan, GitHub Copilot and Codex have free tiers that work fine for this exercise.

For the extraction step itself (turning messy `comments` into structured fields), you will likely want to call an LLM. We recommend using your own key for whichever provider you prefer (Anthropic, OpenAI, Google). If you do not have a key handy, **Google AI Studio** offers a free Gemini API tier that is more than enough for this exercise. Inference cost should stay well under a couple of euros either way - if you find yourself burning more than that, you are probably overbuilding.

You are not required to hit a real LLM if you prefer to mock the call, but a working LLM-backed extraction is a stronger demo.

## Expected Demo

Ship the smallest useful subset that proves the workflow end-to-end. We are looking for one solid pass through classify -> extract -> reason codes -> quote preview, not a feature checklist.

Given a CRM request, a complete demo would:

- Classify the request as `automatable`, `needs_info`, or `manual_review`.
- Extract relevant fields from the messy `comments` text.
- Produce clear `reason_codes` that explain the decision.
- Generate a quote preview with line items when the case is automatable.
- Show where a human reviewer would approve before sending.
- Show what should be sent back to the client when data is missing.

Hint: the request comments are intentionally messy. A good solution will likely use an LLM with structured outputs, or an equivalent schema-first extraction approach, to turn free text into reliable fields before applying business rules.

You do not need to implement real CRM integrations or a real quoting system. Use the provided files as local examples.

## Expected Proposal

Keep it short. Two parts in your README:

**1. One paragraph (~150 words):** what wedge you would ship, what you would deliberately leave out, and where human approval stays in the loop.

**2. A phased roadmap table:** Phase 1 (this wedge), Phase 2, Phase 3 - one to three lines per phase covering scope and what unlocks it.

Also include a short note on which AI tools you used during the exercise and where they helped most.

Risks, failure modes, and tradeoffs will come up in the live session - you do not need to write them up.

## How to Submit

- Push your work to a Git repository (GitHub, GitLab, etc.).
- Share access with **guillem@fluencylabs.ai**.
- Send the repo link by email when you are done.

## Live Session

In the live session (60 minutes, video call), you will:

- Screenshare and demo what you built.
- Explain your tradeoffs and walk through your decisions.
- Adapt the solution live when we introduce a new client constraint.

You are welcome to use AI coding tools during the live session - we expect it. Have your dev environment ready to make changes.
