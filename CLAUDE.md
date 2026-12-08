# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

A Google ADK (Agent Development Kit) multi-agent app that turns a product idea into a marketing campaign brief, using Gemini models through the Google AI Studio API (not Vertex AI). Development is on Windows with a local `.venv`.

## Commands

```powershell
# Install dependencies (google-adk, google-generativeai, python-dotenv)
.venv\Scripts\pip install -r requirements.txt

# Run the ADK dev web UI (http://localhost:8000); run from the repo root, not inside the package
.venv\Scripts\adk web

# Run the agent in the terminal instead
.venv\Scripts\adk run marketing_campaign_agent
```

There is no test suite, linter or build step configured.

The `adk web` server does **not** pick up changes to `agent.py` or `.env` while it is running. Restart it, then click **New Session** in the UI.

## Architecture

- `marketing_campaign_agent/` is the ADK app package. ADK finds it because `__init__.py` imports `agent` and `agent.py` exposes `root_agent`.
- `agent.py` wires the agents: `root_agent` is a `SequentialAgent` ("MarketingCampaignAssistant") that runs its `sub_agents` in order. Each `LlmAgent` writes its final output into session state under its `output_key`, and later agents read it through `state['<key>']` references in their instruction text.
- `instructions.py` holds all prompt strings, and every name `agent.py` imports must be defined there (prompts kept in other files such as `.md` can't be imported, and the server then returns 500 on every message). The five stages, in order, and the state key each one writes:
  1. `MarketResearcher` (`MARKET_RESEARCH_INSTRUCTION`) → `market_research_summary`
  2. `MessagingStrategist` (`MESSAGING_STRATEGIST_INSTRUCTION`) → `key_messaging`
  3. `AdCopyWriter` (`AD_COPY_WRITER_INSTRUCTION`) → `ad_copy_variations`
  4. `VisualSuggester` (`VISUAL_SUGGESTER_INSTRUCTION`) → `visual_concepts`
  5. `CampaignBriefFormatter` (`FORMATTER_INSTRUCTION`) reads all four keys → `final_campaign_brief` (Markdown)

  The state keys named in the prompts must match the `output_key` names exactly. A full run takes about 20 seconds on `gemini-3.5-flash-lite`.

## Configuration and model gotchas

Configuration lives in `marketing_campaign_agent/.env` (gitignored) and is loaded by `python-dotenv` in `agent.py` and by ADK itself:

- `GOOGLE_API_KEY`: the AI Studio key
- `GOOGLE_GENAI_USE_VERTEXAI=FALSE`
- `GOOGLE_GENAI_MODEL`: the model for all agents. The fallback default in `agent.py` should stay in sync with it.
- `ENABLE_GOOGLE_SEARCH`: attaches ADK's `google_search` tool to `MarketResearcher` only when `true`. When it is off, `agent.py` appends a note to the research prompt telling the model to rely on its own knowledge and say so.

Known API behaviour on the current key (as of 2026-12):
- `gemini-2.0-flash` and `gemini-2.5-flash` return 404 (retired or unavailable to new users).
- The project uses `gemini-3.5-flash-lite`: it is stable and quick (1–5s per test request), and Google routes requests for the retired Flash models to it. `gemini-3.1-flash-lite` also responded reliably.
- `gemini-3.7-flash` and `gemini-3.8-flash` return 503/504 (overloaded) most of the time. `gemini-3.6-flash` and `gemini-3.5-flash` work but are slower (8–23s).
- Any request that uses the `google_search` tool returns 429 RESOURCE_EXHAUSTED, because the key has no search-grounding quota. That is why `ENABLE_GOOGLE_SEARCH` defaults to `false`.

To see which models a key can use, call `genai.Client(api_key=...).models.list()` and keep the models whose `supported_actions` include `generateContent`.

## Behavioral guidelines

Behavioral guidelines to reduce common LLM coding mistakes. Merge with project-specific instructions as needed.

**Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks, use judgment.

### 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

### 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

### 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

### 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:
- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

---

**These guidelines are working if:** fewer unnecessary changes in diffs, fewer rewrites due to overcomplication, and clarifying questions come before implementation rather than after mistakes.