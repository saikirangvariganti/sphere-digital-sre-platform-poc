# Blameless Post-Mortem Template

## Incident Title
[Short description — e.g., "API Gateway 5xx spike affecting checkout flow"]

## Metadata
| Field | Value |
|-------|-------|
| **Incident ID** | INC-XXXX |
| **Severity** | SEV1 / SEV2 / SEV3 |
| **Date** | YYYY-MM-DD |
| **Duration** | X hours Y minutes |
| **Incident Commander** | [Name] |
| **Author** | [Name] |
| **Status** | Draft / Reviewed / Complete |

## Impact
- **User-facing impact:** [What users experienced]
- **Services affected:** [List of services]
- **Error budget consumed:** [X minutes of Y remaining]
- **SLO breached:** Yes / No — [Which SLO]
- **Revenue impact:** [Estimated, if applicable]

## Timeline (UTC)
| Time | Event |
|------|-------|
| HH:MM | First alert fires (PagerDuty) |
| HH:MM | On-call engineer acknowledges |
| HH:MM | Investigation begins |
| HH:MM | Root cause identified |
| HH:MM | Mitigation applied |
| HH:MM | Service restored |
| HH:MM | All-clear declared |

## Detection
- **How was the incident detected?** [Alert / Customer report / Manual observation]
- **Time to detect (MTTD):** [X minutes]
- **Was detection automated?** [Yes/No]

## Root Cause
[Detailed technical explanation of what went wrong. Focus on systems, not people.]

## Contributing Factors
1. [Factor 1 — e.g., "Missing circuit breaker on downstream dependency"]
2. [Factor 2 — e.g., "Canary analysis window too short to catch gradual degradation"]
3. [Factor 3]

## Resolution
- **Mitigation:** [What was done to stop the bleeding]
- **Time to mitigate (MTTM):** [X minutes]
- **Fix:** [What was done to fully resolve]
- **Time to resolve (MTTR):** [X minutes]

## What Went Well
- [e.g., "Alerting fired within 2 minutes of degradation"]
- [e.g., "Runbook was accurate and followed step-by-step"]

## What Went Poorly
- [e.g., "Escalation path was unclear — 15 minutes lost"]
- [e.g., "No rollback automation — manual kubectl rollback"]

## Action Items
| ID | Action | Owner | Priority | Due Date | Status |
|----|--------|-------|----------|----------|--------|
| 1 | [Action description] | [Owner] | P1 | YYYY-MM-DD | Open |
| 2 | [Action description] | [Owner] | P2 | YYYY-MM-DD | Open |
| 3 | [Action description] | [Owner] | P3 | YYYY-MM-DD | Open |

## Lessons Learned
1. [Key takeaway]
2. [Key takeaway]

## Appendix
- [Link to dashboards during incident]
- [Link to relevant logs]
- [Link to deploy that triggered issue]
