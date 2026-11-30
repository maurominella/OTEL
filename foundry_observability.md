# Osservabilità delle soluzioni agentiche Microsoft Foundry — Executive Summary

## Obiettivo
Avere una visione completa e correlata del comportamento, dei costi e dell'uso delle soluzioni agentiche costruite su Microsoft Foundry. L'osservabilità deve arrivare fino al livello di utente, dipartimento, Country e Organization.

## Architettura della telemetria: tre flussi complementari

| # | Flusso | Sorgente | Cosa fornisce | Destinazione |
|---|--------|----------|---------------|--------------|
| **A** | **Telemetria applicativa degli agenti** | Foundry (Prompt Agent e Hosted Agent), framework agentici (MAF, LangChain, LangGraph…) e instrumentazione OpenTelemetry del codice | Esecuzione interna dell'agente: passaggi, chiamate ai tool e al modello, token per chiamata, latenze, errori. Se abilitati: prompt e risposte | Application Insights del Foundry Project → Log Analytics |
| **B** | **Audit e consumo** | API Management Premium v2 (resource logs) | Chi ha fatto la chiamata, logging completo delle richieste, token consumati per modello e per chiamata. Base per chargeback e reporting | Azure Monitor → Log Analytics (`ApiManagementGatewayLogs`, `ApiManagementGatewayLlmLog`) |
| **C** | **Tracing distribuito** | API Management (integrazione con Application Insights) | Richieste e dipendenze nel contesto della trace distribuita, metriche dei token con dimensioni di business (utente, dipartimento, Country, Organization) | Application Insights di APIM → Log Analytics (`AppRequests`, `AppDependencies`, `AppTraces`, `AppMetrics`) |

## Consolidamento
- I tre flussi possono scrivere in **workspace Log Analytics separati** oppure in **un unico workspace condiviso**. La scelta dipende solo dalla configurazione delle risorse.
- Un **workspace unico** semplifica query, dashboard e correlazione. Se si mantengono workspace separati, la correlazione resta possibile con query cross-workspace.

## Correlazione end-to-end
- Ogni invocazione di un agente da parte di un utente viene identificata da un **identificativo di correlazione**:
  - lo standard **W3C Trace Context** (`traceparent`), che negli Application Insights diventa `operation_Id`;
  - opzionalmente, un **correlation ID di business** (es. `x-correlation-id`).
- **Requisito:** l'identificativo deve essere **propagato** lungo tutta la catena (client → APIM → agente → modello/tool) e **loggato in modo esplicito** nei resource logs di APIM.
- Così ogni evento dei tre flussi si ricollega alla singola invocazione e la si può ricostruire per intero: chi, cosa, quanto ha consumato, quanto è durata, quale esito ha avuto.

## Attribuzione dei consumi (utente, dipartimento, country, organization...)
- APIM ricava gli attributi di business dall'identità dell'utente (claim del token) o da header dedicati, e li associa alle metriche e ai log dei token.
- **La posizione di APIM nell'architettura è determinante:**
  - **davanti agli agenti** vede l'identità dell'utente ma non tutte le chiamate al modello fatte dall'agente;
  - **tra agenti e modelli (AI Gateway)** misura tutti i token, ma il contesto utente deve essere propagato dall'agente.

## Sicurezza e governance
- I flussi A e (opzionalmente) B possono contenere **dati sensibili** (prompt e risposte).
- Raccomandazioni:
  - controllo degli accessi a livello di tabella o di risorsa;
  - retention differenziata per i dati sensibili;
  - sampling disattivato sui dati usati per audit e chargeback;
  - abilitazione dei contenuti sensibili solo dove serve davvero.

## Benefici
- **Visibilità end-to-end** di ogni interazione utente → agente → modello.
- **FinOps:** chargeback e showback dei token per utente, dipartimento, Country e Organization.
- **Audit e compliance:** tracciabilità completa delle chiamate.
- **Operatività:** diagnosi più rapida di errori e latenze grazie alla correlazione tra flussi.

## Prossimi passi
1. Definire la posizione di APIM (davanti agli agenti e/o come AI Gateway).
2. Definire la strategia dei workspace (unico o separati) e il modello di accesso.
3. Standardizzare la propagazione del correlation ID e degli attributi di business.
4. Configurare logging e metriche in APIM e Foundry.
5. Realizzare query e dashboard di correlazione e di chargeback.
