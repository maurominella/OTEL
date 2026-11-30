# Observability of Microsoft Foundry Agentic Solutions — Executive Summary

## Objective
Achieve a complete, correlated view of the behavior, cost, and usage of the agentic solutions built on Microsoft Foundry. Observability must reach down to the level of user, department, Country, and Organization.

## Telemetry architecture: three complementary flows

| # | Flow | Source | What it provides | Destination |
|---|------|--------|------------------|-------------|
| **A** | **Agent application telemetry** | Foundry (Prompt Agents and Hosted Agents), agentic frameworks (MAF, LangChain, LangGraph…) and OpenTelemetry instrumentation of the code | Internal agent execution: steps, tool and model calls, tokens per call, latencies, errors. If enabled: prompts and responses | Application Insights of the Foundry Project → Log Analytics |
| **B** | **Audit and consumption** | API Management Premium v2 (resource logs) | Who made the call, full request logging, tokens consumed per model and per call. Basis for chargeback and reporting | Azure Monitor → Log Analytics (`ApiManagementGatewayLogs`, `ApiManagementGatewayLlmLog`) |
| **C** | **Distributed tracing** | API Management (Application Insights integration) | Requests and dependencies within the distributed trace context, token metrics with business dimensions (user, department, Country, Organization) | APIM's Application Insights → Log Analytics (`AppRequests`, `AppDependencies`, `AppTraces`, `AppMetrics`) |

> **Note:** APIM does not receive the agents' telemetry. It only records what passes through it over HTTP (requests, responses, headers, claims, tokens read from responses). The agent's internal steps (tools, reasoning, framework steps) are visible only in flow A.

## Consolidation
- The three flows can write to **separate Log Analytics workspaces** or to **a single shared workspace**. The choice depends only on how the resources are configured.
- A **single workspace** simplifies queries, dashboards, and correlation. If separate workspaces are kept, correlation is still possible through cross-workspace queries.
- Log Analytics uses the **same engine as Azure Data Explorer (Kusto/KQL)**. This allows efficient querying of large data volumes, extraction of information from JSON fields, and correlation across the three sources.
- **Efficiency considerations:**
  - frequently used attributes should be extracted at ingestion time (DCR transformations) or pre-aggregated (summary rules);
  - correlation and chargeback require tables on the *Analytics* plan.

## End-to-end correlation
- Each invocation of an agent by a user is identified by a **correlation identifier**:
  - the **W3C Trace Context** standard (`traceparent`), which becomes `operation_Id` in Application Insights;
  - optionally, a **business correlation ID** (e.g. `x-correlation-id`).
- **Requirement:** the identifier must be **propagated** along the whole chain (client → APIM → agent → model/tool) and **explicitly logged** in the APIM resource logs.
- This way every event from the three flows links back to the single invocation, which can be fully reconstructed: who, what, how much was consumed, how long it took, and what the outcome was.

## Consumption attribution (user, department, country, organization...)
- APIM derives business attributes from the user's identity (token claims) or from dedicated headers, and associates them with token metrics and logs.
- **APIM's position in the architecture is decisive:**
  - **in front of the agents** it sees the user's identity but not all the model calls made by the agent;
  - **between agents and models (AI Gateway)** it measures all tokens, but the user context must be propagated by the agent.

### Limitations by agent type
- **Prompt Agents (no code):** the model connection through the AI Gateway supports only **static headers**. APIM therefore sees the identity of the project or agent, not of the user. To attribute consumption to the individual user, **APIM must be placed in front of the agent**.
- **Hosted Agents (custom code):** the code can add headers carrying the user context and the `traceparent` to the model calls as well. In this case end-to-end propagation is complete.

**Recommendation:** APIM **in front of the agents** for per-user attribution; APIM **as an AI Gateway** for model governance (quotas, routing, content safety) and per-agent and per-project accounting.

## Exposing agents through APIM
- APIM publishes the Foundry **agent's Responses endpoint** (`.../agents/<agent>/endpoint/protocols/openai/responses`) as an API. Clients call APIM instead of Foundry.
- **Inbound (user → APIM):** APIM validates the user's Entra token. The token is issued for an audience dedicated to the gateway, not for Foundry. APIM derives business attributes from the token claims.
- **Outbound (APIM → Foundry):** APIM calls the agent with **its own managed identity**, which is assigned the **Foundry Agent Consumer** role on the agent (or on the project).
- **Users need no roles on Foundry.** Together with private networking and disabled public access, this prevents bypassing the gateway.
- **Consequence:** Foundry sees APIM as the caller, not the user. The user is reconstructed via the correlation ID.
- **Consumption:** APIM reads from the response the **aggregated** tokens of the entire agent execution. Per-model-call detail remains in flow A (or in APIM, if also used as an AI Gateway). Streaming responses require dedicated handling.
- **User identity toward downstream services (OBO / identity passthrough):** supported only by some Foundry tools. For custom services it generally requires the user to re-authenticate, or dedicated solutions (e.g. an OBO token issued by APIM and passed to the agent). It must be assessed case by case, as it affects the choice between APIM's managed identity and forwarding the user token.

## Extraction and visualization in Power BI

### Guiding principle
**Log data is aggregated at the source (Kusto). Master data is joined at the destination (Power BI semantic model).**

### At the source (Log Analytics / Kusto)
- Filtering, JSON field extraction, and **aggregation** of consumption, e.g. by user, day, agent, and model. Individual traces do not reach Power BI.
- **Recording "point-in-time" attributes**, such as department, Country, and Organization taken from the token claims via APIM. This keeps historical consumption attributed to the department in effect when it occurred.

### At the destination (Power BI semantic model)
- **Star schema:**
  - consumption fact table, fed by the logs;
  - **User** dimension table, fed by Microsoft Graph (e.g. current department) and the corporate database (e.g. tax code);
  - the two tables are linked by a stable key (Entra objectId).
- **Personal data (e.g. tax code) is never written to the logs.** It stays in the semantic model, protected by **row-level and column/object-level security (RLS/OLS)**.
- Sources with different refresh frequencies (continuous logs, slowly changing master data) are refreshed independently.
- If a history of master-data changes is needed, the User dimension handles it (SCD type 2).

### Recommended pipeline
1. **Log Analytics:** summary rules and/or Data Export to **Microsoft Fabric** (Eventhouse/Lakehouse) or Azure Data Explorer.
2. **Master data:** load data from Microsoft Graph and the corporate database into Fabric via pipelines.
3. **Semantic model:** star schema with RLS/OLS, on top of which the **Power BI reports** are built.

> Connecting Power BI directly to Log Analytics is possible, but has volume and refresh-frequency limits. It is suitable only for prototypes or small volumes.

| Processing | Where |
|---|---|
| Filtering, JSON parsing, token aggregation | At the source (Kusto) |
| Attributes to record at call time (department, Country, Organization from the token) | At the source (APIM) |
| Master data and personal data (up-to-date Graph data, tax code) | At the destination (semantic model, RLS/OLS) |

## Security and governance
- Flows A and (optionally) B may contain **sensitive data** (prompts and responses).
- Recommendations:
  - access control at table or resource level;
  - differentiated retention for sensitive data;
  - sampling disabled on data used for audit and chargeback;
  - sensitive content enabled only where truly needed;
  - no personal master data (e.g. tax code) in the logs: it is handled only in the reporting layer, with RLS/OLS;
  - agent access allowed only through APIM (private networking and least privilege).

## Benefits
- **End-to-end visibility** of every user → agent → model interaction.
- **FinOps:** token chargeback and showback by user, department, Country, and Organization.
- **Audit and compliance:** full traceability of calls.
- **Operations:** faster diagnosis of errors and latencies thanks to cross-flow correlation.
- **Reporting:** Power BI dashboards enriched with master data, without exposing personal data in the logs.

## Next steps
1. Define APIM's position (in front of the agents and/or as an AI Gateway).
2. Define the workspace strategy (single or separate) and the access model.
3. Standardize propagation of the correlation ID and business attributes.
4. Configure logging and metrics in APIM and Foundry.
5. Assess identity requirements toward downstream services (OBO / identity passthrough).
6. Build the data pipeline to Fabric and the Power BI semantic model (facts + User dimension, RLS/OLS).
7. Build correlation and chargeback queries and dashboards.
