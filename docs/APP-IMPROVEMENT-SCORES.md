# Provisional app improvement ledger

These are expert estimates of maturity, not measured test-pass rates, reliability or safety percentages. Reassess after Android/device verification. Android Auto and battery testing are excluded from this sequence.

| Category | Baseline | Current | Change | Evidence / remaining gap |
|---|---:|---:|---:|---|
| Route avoidance | 15% | 65% | +50 points | Local implementation and focused graph/policy tests; Android/device validation pending |
| ETA and traffic awareness | 40% | 60% | +20 points | Segment timing, traffic freshness/source disclosure and focused tests; no new live feed or road calibration |
| Documentation and user expectations | 45% | 75% | +30 points | In-app help, current-source guide and actionable messages; device presentation and private-release README sync pending |
| Accessibility and large text | 50% | 70% | +20 points | Larger targets, reflow and labels; sizing-policy tests pass; actual device audit and Android build pending |
| Map freshness/publication | 50% | 70% | +20 points | Source dates/status, atomic catalog pair, verified local shard resume and focused tests; full publication and Android/device proof pending |
| Routing coverage | 55% | 60% | +5 points | A damaged covering region no longer blocks healthy independent candidates; no new geographic data or cross-region routing; Android/device proof pending |
| Voice input | 55% | 65% | +10 points | Review/choose recognitions, bounded input, state/cancellation guards and provider messages; real recognition and Android lifecycle proof pending |
| Code maintainability | 55% | 60% | +5 points | Voice input separated into an Android controller and pure Java policy/session rules; the rest of MainActivity remains large |

Next lowest included categories: ETA/traffic, routing coverage and code maintainability — 60% each. Other baseline scores remain unchanged. See ROUTE-AVOIDANCE.md, ETA-TRAFFIC-VERIFICATION.md and DOCUMENTATION-VERIFICATION.md for scope and evidence.

Map freshness evidence: MAP-FRESHNESS-VERIFICATION.md. New work is collected on development integration branches; main/release verification is deferred until requested.

Regional recovery evidence: REGIONAL-COVERAGE-VERIFICATION.md.

Voice and maintainability evidence: VOICE-INPUT-VERIFICATION.md.

Pin selection and GPS delivery: PIN-GPS-VERIFICATION.md. New capability and GPS cache/order hardening implemented with focused host evidence. Existing percentages remain unchanged pending Android gesture/lifecycle and real-device GPS validation; no prior standalone pin/GPS baseline is invented. Next lowest remains ETA/traffic, routing coverage and code maintainability at 60%.

GPS system pass for 2.3.17: GPS-SYSTEM-VERIFICATION.md. All five implementation/work items are included; synthetic Android scenarios and release validation run under the user-authorized full verification phase. Physical reception comparisons remain pending, so no competitor accuracy percentages are assigned.
