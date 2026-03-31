# SRE Platform POC — Sphere Digital

Production-grade Site Reliability Engineering platform demonstrating multi-region Kubernetes operations, SLI/SLO management, progressive delivery, incident response, and full observability.

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                   SRE Platform                       │
├──────────┬──────────┬──────────┬────────────────────┤
│ Terraform│Kubernetes│ Observ.  │  Incident Mgmt     │
│ IaC      │ Workloads│ Stack    │  & Runbooks        │
├──────────┼──────────┼──────────┼────────────────────┤
│ VPC      │ Deploymt │Prometheus│  Post-mortem       │
│ EKS x2   │ Services │ Grafana  │  Templates         │
│ RDS      │ Canary   │ Alerting │  Response Playbook │
│ Multi-rgn│ Blue/Grn │ SLO Burn │  Escalation Matrix │
└──────────┴──────────┴──────────┴────────────────────┘
```

## Components

### 1. Terraform IaC (`terraform/`)
- **VPC Module**: Multi-AZ networking with public/private subnets
- **EKS Module**: Managed Kubernetes clusters with node groups, IRSA, cluster autoscaler
- **RDS Module**: PostgreSQL with multi-AZ failover
- **Environments**: Dev and Prod with variable separation

### 2. SLI/SLO Definitions (`slo/`)
- Service-level indicators for latency, availability, throughput
- Prometheus recording rules for SLO calculation
- Error budget burn-rate computation

### 3. Observability Stack (`observability/`)
- **Prometheus**: Scrape configs, recording rules, alerting rules
- **Grafana**: SLO burn-rate dashboards, service health panels
- **Alerting**: Multi-window burn-rate alerts, PagerDuty integration

### 4. Progressive Delivery (`deployments/`)
- **Canary**: Argo Rollouts with Prometheus metrics analysis
- **Blue-Green**: Zero-downtime deployment with automated promotion

### 5. Incident Management (`incident-management/`)
- Blameless post-mortem templates
- Incident response runbooks
- Severity classification and escalation matrix

### 6. CI/CD Pipeline (`.github/workflows/`)
- Multi-stage pipeline: lint, test, security scan, deploy
- Canary promotion gates based on SLO metrics
- Automated rollback on SLO breach

## Quick Start

```bash
# Validate Terraform
cd terraform/environments/dev
terraform init && terraform validate

# Run tests
cd tests
python -m pytest unit/ -v
python -m pytest integration/ -v

# Deploy observability stack
kubectl apply -f observability/prometheus/
kubectl apply -f observability/grafana/
kubectl apply -f slo/recording-rules/
```

## Testing

- **Unit tests**: Terraform plan validation, SLO calculation, alert rule syntax
- **Integration tests**: End-to-end deployment flow, observability pipeline, incident workflow

```bash
python -m pytest tests/ -v --tb=short
```

## Tech Stack

| Category | Tools |
|----------|-------|
| IaC | Terraform, CloudFormation |
| Container Orchestration | Kubernetes (EKS), Docker, Helm |
| CI/CD | GitHub Actions, ArgoCD, Argo Rollouts |
| Observability | Prometheus, Grafana, Datadog, OpenTelemetry |
| Alerting | PagerDuty, Prometheus Alertmanager |
| Progressive Delivery | Flagger, Argo Rollouts |
| Languages | Python, Go, Bash, HCL |
