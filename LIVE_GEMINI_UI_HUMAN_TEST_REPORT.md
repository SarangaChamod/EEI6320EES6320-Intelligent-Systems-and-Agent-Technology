# Live Gemini UI Human Test Report

Date: 2026-12-13

## Method

All scenarios below were exercised through the running Next.js dashboard in Chrome using normal visible controls. No scenario was driven through API calls or browser JavaScript. The backend/frontend were started locally for the session and stopped afterward.

## Results

| Scenario | UI result |
|---|---|
| Dashboard startup | PASS — dashboard loaded with approved white layout. |
| Agent 1 natural-language report | PASS — flood report was analyzed; Flood, Ragama, Gampaha, 600 affected, 20 medical, and 30 vulnerable were populated. |
| Provider/fallback source | PASS — UI showed `Controlled fallback` and explicitly explained Gemini was unavailable; it did not claim Gemini success. |
| Reviewed save | PASS — Save incident displayed success and incident #5 appeared in the register. |
| Agent 2 complete assessment | PASS — details showed score, risk level, status, source, confidence, priority reason, impact assessment, and factor explanations. |
| Contradictory populations | PASS — editing #5 to affected 10, vulnerable 20, medical 12 displayed `Needs Information`; details showed both contradiction limitations. |
| Critical scenario | PASS — editing #5 to affected 1,200, vulnerable 200, medical 50, Critical displayed `Critical` and a 95.45 score. |
| Agent 3 recommendation | PASS — selecting #5 in Resources displayed local and regional backup recommendations, shortage quantities, and deterministic explanations. |
| No automatic allocation | PASS — UI stated recommendations do not change inventory until explicitly confirmed; confirmed allocations remained empty before confirmation. |
| Missing information | PASS — entering “There is a landslide near the highway.” showed `Review assumptions: Affected population was not stated.` and left the report unsaved. |
| Browser console | PASS — no error or warning entries were observed after local server configuration was aligned. |

## Limitations

- The live provider was rate-limited (HTTP 429) during this session, so the UI correctly exercised fallback rather than displaying a live `gemini` source.
- One new test incident (#5) was intentionally left in the local database for inspection. No pre-existing incident was deleted or overwritten.
- Resource confirmation/release safety was verified in the earlier isolated workflow report; this browser-only run intentionally stopped at recommendation preview to avoid changing inventory through the UI.

## Verdict

**PASS WITH MINOR ISSUES** — all human-visible workflows behaved correctly; live Gemini success remains blocked by provider rate limiting.
