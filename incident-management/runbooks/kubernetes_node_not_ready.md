# Runbook: Kubernetes Node Not Ready

## Alert
`KubernetesNodeNotReady` — A cluster node has been in NotReady state for 5+ minutes

## Severity
SEV2 — Investigate promptly; workloads may be rescheduling

## Triage Steps

### 1. Identify Affected Node
```bash
kubectl get nodes -o wide
kubectl describe node <NODE_NAME> | grep -A 10 Conditions
```

### 2. Check Node Events
```bash
kubectl get events --field-selector involvedObject.name=<NODE_NAME> --sort-by='.lastTimestamp'
```

### 3. Check Kubelet and System Logs
```bash
# SSH to node (if accessible)
journalctl -u kubelet --since "30 minutes ago" | tail -100
journalctl -u containerd --since "30 minutes ago" | tail -100

# Check disk pressure
df -h
# Check memory
free -m
```

### 4. Check Pod Impact
```bash
# Pods on the affected node
kubectl get pods --all-namespaces --field-selector spec.nodeName=<NODE_NAME>

# Check for evictions
kubectl get events --all-namespaces --field-selector reason=Evicted --sort-by='.lastTimestamp'
```

## Mitigation

### Cordon and Drain
```bash
kubectl cordon <NODE_NAME>
kubectl drain <NODE_NAME> --ignore-daemonsets --delete-emptydir-data --grace-period=60
```

### If EKS Managed Node Group — Replace Node
```bash
aws eks update-nodegroup-config \
  --cluster-name sphere-sre-prod-eks \
  --nodegroup-name sphere-sre-prod-eks-nodes \
  --scaling-config desiredSize=<CURRENT+1>

# After new node is ready, terminate the bad node
aws ec2 terminate-instances --instance-ids <INSTANCE_ID>
```

## Post-Incident
- [ ] Verify all pods rescheduled successfully
- [ ] Check cluster autoscaler logs
- [ ] Update node health monitoring if detection was slow
