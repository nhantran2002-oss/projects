# AI Agentic Architecture for Infrastructure Diagnostic Automation

## 📋 Executive Summary

**Goal:** Build a hybrid AI agent system to automate diagnostic and root cause analysis for OpenStack + Ceph + Juniper Contrail infrastructure.

**Target Team:** Compute & Storage Team (Level 3)

**Key Benefits:**
- Reduce MTTR (Mean Time To Resolution) by 40-60%
- Automate 30-50% of L2/L3 incidents
- Enable proactive issue detection
- Scale support without proportional headcount growth

---

## 🏗️ High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         Data Sources Layer                              │
├─────────────────────────────────────────────────────────────────────────┤
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐  │
│  │OpenStack │  │   Ceph   │  │ Contrail │  │  Metrics │  │  Alerts  │  │
│  │  (Nova,  │  │ (OSD,    │  │ (Network │  │(Prometheus│  │(Alertmgr)│  │
│  │  Cinder, │  │  MGR,    │  │  Policy) │  │, Telegraf)│  │          │  │
│  │  Neutron)│  │  MON)    │  │          │  │          │  │          │  │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘  │
│       │             │             │             │             │        │
│       └─────────────┴─────────────┴─────────────┴─────────────┘        │
│                                  │                                     │
│                              Log Stream                                │
└──────────────────────────────────┼─────────────────────────────────────┘
                                   │
                                   ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                      Data Processing Layer                              │
├─────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐     │
│  │   Log Ingestion │    │   Event Buffer  │    │   Context Store │     │
│  │   (Fluentd/     │───▶│   (Redis/Kafka) │───▶│   (Elasticsearch│     │
│  │    Filebeat)    │    │                 │    │    / Timescale) │     │
│  └─────────────────┘    └─────────────────┘    └─────────────────┘     │
└─────────────────────────────────────────────────────────────────────────┘
                                   │
                                   ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                      AI Agent Orchestration Layer                      │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                    Router Agent (GPT-4o)                        │   │
│  │  - Classify incident type                                       │   │
│  │  - Route to appropriate specialist agent                        │   │
│  │  - Escalation decisions                                         │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                   │                                     │
│         ┌─────────────────────────┼─────────────────────────┐          │
│         ▼                         ▼                         ▼          │
│  ┌──────────────┐        ┌──────────────┐        ┌──────────────┐     │
│  │  Diagnostic  │        │   Root Cause │        │  Remediation │     │
│  │   Agent      │        │    Agent     │        │    Agent     │     │
│  │  (Gemini 1.5)│        │   (GPT-4o)   │        │   (Qwen 72B) │     │
│  │              │        │              │        │              │     │
│  │ - Log        │        │ - Pattern    │        │ - Playbook   │     │
│  │   correlation│        │   matching   │        │   execution  │     │
│  │ - Anomaly    │        │ - Causal     │        │ - Auto-heal  │     │
│  │   detection  │        │   analysis   │        │ - Validation │     │
│  │ - Temporal   │        │ - Evidence   │        │              │     │
│  │   analysis   │        │   gathering  │        │              │     │
│  └──────────────┘        └──────────────┘        └──────────────┘     │
│         │                         │                         │          │
│         └─────────────────────────┼─────────────────────────┘          │
│                                   │                                     │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                    Human-in-the-Loop                            │   │
│  │  - L2/L3 Engineer approval for critical actions                 │   │
│  │  - Feedback collection                                          │   │
│  │  - Escalation interface                                         │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
                                   │
                                   ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                      Action & Integration Layer                        │
├─────────────────────────────────────────────────────────────────────────┤
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐│
│  │  OpenStack   │  │   Ceph CLI   │  │  Contrail    │  │  Ticketing   ││
│  │  API Client  │  │  Executor    │  │  API Client  │  │  System      ││
│  └──────────────┘  └──────────────┘  └──────────────┘  └──────────────┘│
│                                                                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐                  │
│  │  Notification│  │  Dashboard   │  │  Knowledge   │                  │
│  │  (Slack/     │  │  (Grafana/   │  │  Base        │                  │
│  │   Telegram)  │  │   Custom)    │  │  (Vector DB) │                  │
│  └──────────────┘  └──────────────┘  └──────────────┘                  │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 🤖 Model Selection Strategy

### Model Routing Matrix

| Task Type | Primary Model | Fallback | Why |
|-----------|---------------|----------|-----|
| **Log Ingestion** | Gemini 1.5 Pro | GPT-4o | 1M context = fewer API calls |
| **Pattern Detection** | Gemini 1.5 Pro | GPT-4o | Temporal correlation across services |
| **Root Cause Analysis** | GPT-4o | Claude 3.5 | Best technical reasoning |
| **Playbook Generation** | GPT-4o | Qwen 72B | Excellent code/CLI quality |
| **Simple Queries** | GPT-4o Mini | Qwen 3.5-27B | Cost-efficient |
| **Code Execution** | Qwen 72B (self-host) | GPT-4o | Security, no data exfiltration |

### Cost Optimization

```
┌─────────────────────────────────────────────────────────────┐
│  Tier 1: High-Volume, Low-Cost (80% of traffic)            │
│  → GPT-4o Mini for simple queries, status checks           │
│  → Cost: ~$0.15/1K queries                                 │
├─────────────────────────────────────────────────────────────┤
│  Tier 2: Medium Complexity (15% of traffic)                │
│  → Gemini 1.5 Pro for log analysis                         │
│  → Cost: ~$3.50/1M tokens                                  │
├─────────────────────────────────────────────────────────────┤
│  Tier 3: Complex Analysis (5% of traffic)                  │
│  → GPT-4o for root cause, playbook generation              │
│  → Cost: ~$5/1M input, $15/1M output                       │
└─────────────────────────────────────────────────────────────┘
```

**Estimated Monthly Cost (100K incidents/month):**
- Tier 1: $15
- Tier 2: $350
- Tier 3: $250
- **Total: ~$615/month**

---

## 🔄 Agent Workflows

### Workflow 1: Incident Detection & Triage

```
1. Alert triggered (Prometheus/Alertmanager)
   │
   ▼
2. Router Agent (GPT-4o) classifies:
   - Severity: P1/P2/P3
   - Type: Storage/Compute/Network
   - Confidence score
   │
   ▼
3. If confidence < 80% → Escalate to L2 human
   If confidence ≥ 80% → Auto-process
   │
   ▼
4. Diagnostic Agent (Gemini 1.5 Pro):
   - Fetch last 24h logs from relevant services
   - Identify anomalies
   - Correlate events across services
   │
   ▼
5. Output: Initial diagnosis + confidence score
```

### Workflow 2: Root Cause Analysis

```
1. Diagnostic Agent identifies potential causes
   │
   ▼
2. Root Cause Agent (GPT-4o):
   - Deep dive into specific service logs
   - Apply causal reasoning frameworks
   - Cross-reference with known issues (Knowledge Base)
   │
   ▼
3. Generate Root Cause Report:
   - Primary cause (with evidence)
   - Contributing factors
   - Timeline of events
   - Confidence score
   │
   ▼
4. If confidence < 70% → Escalate to L3 human
   If confidence ≥ 70% → Proceed to remediation
```

### Workflow 3: Automated Remediation

```
1. Root Cause Agent identifies fixable issue
   │
   ▼
2. Remediation Agent (Qwen 72B - self-hosted):
   - Select appropriate playbook
   - Generate execution commands
   - Validate safety constraints
   │
   ▼
3. Human-in-the-Loop (for P1/P2):
   - L2/L3 engineer approves action
   - Timeout: 5 minutes for P1, 15 minutes for P2
   │
   ▼
4. Execute remediation:
   - Run commands via secure executor
   - Monitor execution
   - Validate success
   │
   ▼
5. Post-remediation:
   - Verify service health
   - Update incident ticket
   - Learn from outcome (feedback loop)
```

---

## 📊 Data Flow Example: Ceph OSD Failure

```
┌─────────────────────────────────────────────────────────────────┐
│  TRIGGER: Ceph OSD down alert                                   │
└─────────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│  Diagnostic Agent (Gemini 1.5 Pro)                              │
│  Input:                                                         │
│  - Ceph MON logs (last 6h): 50K lines                          │
│  - Ceph OSD logs (affected node): 100K lines                   │
│  - OpenStack Nova logs (instances on node): 30K lines          │
│  - Network metrics (Contrail): 10K data points                 │
│  Total: ~190K lines → Fits in 1M context ✅                    │
│                                                                 │
│  Analysis:                                                      │
│  - OSD stopped responding at 02:15:32                         │
│  - Network interface flapping detected at 02:15:30            │
│  - Multiple instances reported I/O errors at 02:15:35         │
│  - Pattern matches known issue: NIC driver bug                │
│                                                                 │
│  Output:                                                        │
│  "Primary symptom: OSD down                                    │
│   Likely cause: Network interface failure                      │
│   Confidence: 85%"                                             │
└─────────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│  Root Cause Agent (GPT-4o)                                      │
│  Input:                                                         │
│  - Diagnostic output                                           │
│  - Detailed NIC logs (dmesg, ethtool)                          │
│  - Hardware inventory (node specs, firmware versions)          │
│  - Known issues database                                       │
│                                                                 │
│  Analysis:                                                      │
│  - NIC model: Mellanox ConnectX-4                              │
│  - Driver version: 5.4-1.0.1.1 (known bug)                    │
│  - Firmware: 16.31.1005 (unaffected)                          │
│  - Match: Bug MLNX_12345 - causes intermittent drops          │
│                                                                 │
│  Output:                                                        │
│  "Root Cause: NIC driver bug (MLNX_12345)                     │
│   Evidence: Driver version matches affected range             │
│   Confidence: 92%"                                             │
└─────────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│  Remediation Agent (Qwen 72B)                                   │
│  Input:                                                         │
│  - Root cause: NIC driver bug                                  │
│  - Affected nodes: 1                                           │
│  - Impact: 5 instances, 12 volumes                             │
│                                                                 │
│  Playbook Selection:                                            │
│  1. Live migration instances to other nodes                    │
│  2. Drain node from Ceph cluster                               │
│  3. Update NIC driver                                          │
│  4. Reboot node                                                │
│  5. Re-add to Ceph cluster                                     │
│  6. Verify health                                              │
│                                                                 │
│  Generated Commands:                                            │
│  ```bash                                                       │
│  # Step 1: Migrate instances                                   │
│  openstack server list --host <node> | while read id; do       │
│    openstack server migrate $id --auto-rescue                  │
│  done                                                          │
│                                                                 │
│  # Step 2: Drain from Ceph                                     │
│  ceph osd out <osd_id>                                        │
│  ceph osd stop <osd_id>                                       │
│  ...                                                           │
│  ```                                                            │
│                                                                 │
│  Safety Checks:                                                 │
│  ✅ No P1 workloads on node                                     │
│  ✅ Sufficient capacity on target nodes                         │
│  ✅ Maintenance window approved                                 │
└─────────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│  Human Approval (L3 Engineer)                                   │
│  - Review: Root cause, remediation plan, risk assessment       │
│  - Action: Approve / Reject / Modify                           │
│  - Timeout: 15 minutes (auto-escalate if no response)          │
└─────────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│  Execution & Monitoring                                         │
│  - Execute playbook step-by-step                               │
│  - Monitor each step for success                               │
│  - Rollback on failure                                         │
│  - Update ticket with progress                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🔒 Security & Compliance

### Data Privacy

```
┌─────────────────────────────────────────────────────────────┐
│  Data Classification & Routing                              │
├─────────────────────────────────────────────────────────────┤
│  Public Data (safe for external APIs):                      │
│  - Log patterns (sanitized)                                 │
│  - Error codes                                              │
│  - Generic diagnostics                                      │
│  → Gemini 1.5 Pro, GPT-4o                                   │
├─────────────────────────────────────────────────────────────┤
│  Sensitive Data (internal only):                            │
│  - IP addresses                                             │
│  - Hostnames                                                │
│  - Credentials                                              │
│  → Qwen 72B (self-hosted)                                   │
├─────────────────────────────────────────────────────────────┤
│  Execution Commands (never external):                       │
│  - CLI commands                                             │
│  - API calls                                                │
│  → Qwen 72B (self-hosted) + Human approval                  │
└─────────────────────────────────────────────────────────────┘
```

### Access Control

| Component | Access Level | Authentication |
|-----------|--------------|----------------|
| Log Ingestion | Read-only | Service account |
| Diagnostic Agent | Read-only | API key |
| Root Cause Agent | Read-only | API key |
| Remediation Agent | Read + Write | OAuth + MFA |
| Human Interface | Full | LDAP + MFA |

---

## 📈 Success Metrics

### Phase 1 (Months 1-3): Foundation

| Metric | Target |
|--------|--------|
| Incidents processed by AI | 10% |
| Mean time to diagnosis | < 5 minutes |
| Human satisfaction score | > 4/5 |

### Phase 2 (Months 4-6): Expansion

| Metric | Target |
|--------|--------|
| Incidents processed by AI | 30% |
| Auto-remediation rate | 15% |
| MTTR reduction | 25% |

### Phase 3 (Months 7-12): Optimization

| Metric | Target |
|--------|--------|
| Incidents processed by AI | 50% |
| Auto-remediation rate | 40% |
| MTTR reduction | 50% |

---

## 🛠️ Implementation Roadmap

### Week 1-2: Infrastructure Setup

- [ ] Deploy log aggregation (Fluentd + Elasticsearch)
- [ ] Set up Redis/Kafka for event buffering
- [ ] Configure API access for all models
- [ ] Build basic agent framework

### Week 3-4: Diagnostic Agent

- [ ] Implement log ingestion pipeline
- [ ] Build pattern detection for common issues
- [ ] Integrate with Gemini 1.5 Pro
- [ ] Test with historical incidents

### Week 5-6: Root Cause Agent

- [ ] Build causal reasoning framework
- [ ] Integrate with GPT-4o
- [ ] Connect to knowledge base
- [ ] Implement confidence scoring

### Week 7-8: Remediation Agent

- [ ] Deploy Qwen 72B on-prem
- [ ] Build playbook library
- [ ] Implement safe execution framework
- [ ] Add human-in-the-loop interface

### Week 9-10: Integration & Testing

- [ ] End-to-end testing
- [ ] Performance optimization
- [ ] Security audit
- [ ] Documentation

### Week 11-12: Pilot Launch

- [ ] Select pilot team (2-3 engineers)
- [ ] Limited scope (storage issues only)
- [ ] Collect feedback
- [ ] Iterate and improve

---

## 💰 Cost-Benefit Analysis

### Investment

| Item | Cost |
|------|------|
| API Costs (monthly) | $615 |
| Qwen 72B Infrastructure (4x A100) | $5,000/month |
| Development (3 engineers, 3 months) | $90,000 |
| **Total Year 1** | **~$150,000** |

### Savings (Year 1)

| Benefit | Value |
|---------|-------|
| Reduced L3 overtime (20%) | $60,000 |
| Faster MTTR (50% reduction) | $100,000 |
| Reduced incidents (10%) | $50,000 |
| **Total Year 1** | **~$210,000** |

### ROI

- **Year 1 ROI:** 40%
- **Payback Period:** 8 months
- **Year 2 Savings:** ~$300,000 (no dev costs)

---

## 🚨 Risk Mitigation

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| False positives in diagnosis | Medium | High | Human approval for P1/P2 |
| Model API downtime | Low | Medium | Multi-model fallback |
| Security breach via commands | Low | Critical | Self-hosted execution + approval |
| Team resistance | Medium | Medium | Training + gradual rollout |
| Cost overrun | Low | Low | Usage monitoring + alerts |

---

## 📞 Next Steps

1. **Review this architecture** with technical team
2. **Identify pilot use cases** (start with 2-3 common issues)
3. **Set up development environment** for agent framework
4. **Begin with Diagnostic Agent** (lowest risk, highest value)
5. **Iterate based on feedback**

---

*Document Version: 1.0*
*Created: 2026-04-09*
*Author: Trợ Lý 888 🦞*
