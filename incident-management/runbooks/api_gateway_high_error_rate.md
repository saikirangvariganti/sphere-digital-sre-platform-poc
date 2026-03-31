# Runbook: API Gateway High Error Rate

## Alert
`APIGatewayHighBurnRateCritical` — API gateway burning error budget at 14.4x rate

## Severity
SEV1 — Immediate response required

## Dashboards
- SLO Burn Rate: `https://grafana.internal/d/slo-burn-rate/api-gateway`
- Service Health: `https://grafana.internal/d/service-health/api-gateway`

## Triage Steps

### 1. Confirm the Alert
```bash
# Check current error rate
curl -s "http://prometheus:9090/api/v1/query?query=slo:api_gateway:burn_rate:5m" | jq '.data.result[0].value[1]'

# Check which status codes are elevated
curl -s "http://prometheus:9090/api/v1/query?query=sum(rate(http_requests_total{service=\"api-gateway\"}[5m]))by(code)" | jq '.data.result'
```

### 2. Check Recent Deployments
```bash
# Check recent rollouts
kubectl -n production get rollout api-gateway -o json | jq '.status'

# Check deployment history
kubectl -n production rollout history rollout/api-gateway
```

### 3. Check Downstream Dependencies
```bash
# Check dependency health
kubectl -n production get pods -l app=api-gateway -o wide
kubectl -n production logs -l app=api-gateway --tail=50 | grep -i error

# Check database connectivity
kubectl -n production exec deploy/api-gateway -- curl -s localhost:8080/healthz/dependencies
```

### 4. Check Resource Pressure
```bash
# Node resource usage
kubectl top nodes
kubectl top pods -n production -l app=api-gateway

# Check for OOMKills
kubectl -n production get events --field-selector reason=OOMKilling --sort-by='.lastTimestamp'
```

## Mitigation Actions

### If caused by bad deployment:
```bash
# Abort canary rollout
kubectl -n production argo rollouts abort api-gateway

# Or rollback to previous version
kubectl -n production argo rollouts undo api-gateway
```

### If caused by downstream dependency:
```bash
# Enable circuit breaker (if not already)
kubectl -n production patch configmap api-gateway-config --patch '{"data":{"CIRCUIT_BREAKER_ENABLED":"true"}}'
kubectl -n production rollout restart deployment/api-gateway
```

### If caused by resource exhaustion:
```bash
# Scale up
kubectl -n production scale rollout api-gateway --replicas=10

# Check HPA status
kubectl -n production get hpa api-gateway
```

## Escalation
| Time Since Alert | Action |
|-----------------|--------|
| 0 min | On-call engineer begins triage |
| 15 min | If not mitigated, page secondary on-call |
| 30 min | If not mitigated, page engineering lead |
| 60 min | If not resolved, declare SEV1 and open war room |

## Post-Incident
- [ ] Update error budget tracking
- [ ] Create post-mortem document
- [ ] Schedule post-mortem review within 48 hours
