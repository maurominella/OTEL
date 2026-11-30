# Osservabilità delle soluzioni agentiche Microsoft Foundry — Executive Summary

## Obiettivo
Avere una visione completa e correlata del comportamento, dei costi e dell'uso delle soluzioni agentiche costruite su Microsoft Foundry. L'osservabilità deve arrivare fino al livello di utente, dipartimento, Country e Organization.

## Architettura della telemetria: tre flussi complementari

| # | Flusso | Sorgente | Cosa fornisce | Destinazione |
|---|--------|----------|---------------|--------------|
| **A** | **Telemetria applicativa degli agenti** | Foundry (Prompt Agent e Hosted Agent), framework agentici (MAF, LangChain, LangGraph…) e instrumentazione OpenTelemetry del codice | Esecuzione interna dell'agente: passaggi, chiamate ai tool e al modello, token per chiamata, latenze, errori. Se abilitati: prompt e risposte | Application Insights del Foundry Project → Log Analytics |
| **B** | **Audit e consumo** | API Management Premium v2 (resource logs) | Chi ha fatto la chiamata, logging completo delle richieste, token consumati per modello e per chiamata. Base per chargeback e reporting | Azure Monitor → Log Analytics (`ApiManagementGatewayLogs`, `ApiManagementGatewayLlmLog`) |
| **C** | **Tracing distribuito** | API Management (integrazione con Application Insights) | Richieste e dipendenze nel contesto della trace distribuita, metriche dei token con dimensioni di business (utente, dipartimento, Country, Organization) | Application Insights di APIM → Log Analytics (`AppRequests`, `AppDependencies`, `AppTraces`, `AppMetrics`) |

> **Nota:** APIM non riceve la telemetria degli agenti. Registra solo ciò che passa da lui via HTTP (richieste, risposte, header, claim, token letti dalle risposte). I passaggi interni dell'agente (tool, ragionamento, step del framework) restano visibili solo nel flusso A.

## Consolidamento
- I tre flussi possono scrivere in **workspace Log Analytics separati** oppure in **un unico workspace condiviso**. La scelta dipende solo dalla configurazione delle risorse.
- Un **workspace unico** semplifica query, dashboard e correlazione. Se si mantengono workspace separati, la correlazione resta possibile con query cross-workspace.
- Log Analytics usa lo **stesso motore di Azure Data Explorer (Kusto/KQL)**. Questo permette di interrogare in modo efficiente grandi volumi di dati, estrarre informazioni dai campi JSON e correlare le tre sorgenti.
- **Attenzione all'efficienza:**
  - gli attributi usati spesso conviene estrarli già in fase di ingestion (trasformazioni DCR) o pre-aggregarli (summary rules);
  - per correlazione e chargeback servono tabelle con piano *Analytics*.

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

### Limiti per tipologia di agente
- **Prompt Agent (senza codice):** la connessione al modello tramite AI Gateway supporta solo **header statici**. APIM quindi vede l'identità del progetto o dell'agente, non quella dell'utente. Per attribuire i consumi al singolo utente bisogna posizionare **APIM davanti all'agente**.
- **Hosted Agent (codice proprio):** il codice può aggiungere gli header con il contesto utente e il `traceparent` anche alle chiamate verso il modello. In questo caso la propagazione end-to-end è completa.

**Raccomandazione:** APIM **davanti agli agenti** per l'attribuzione per utente; APIM **come AI Gateway** per la governance dei modelli (quote, routing, content safety) e il conteggio per agente e progetto.

## Esposizione degli agenti tramite APIM
- APIM pubblica come API il **Responses endpoint dell'agente** Foundry (`.../agents/<agent>/endpoint/protocols/openai/responses`). I client chiamano APIM invece di Foundry.
- **Ingresso (utente → APIM):** APIM valida il token Entra dell'utente. Il token è emesso per un'audience dedicata al gateway, non per Foundry. Dai claim del token APIM ricava gli attributi di business.
- **Uscita (APIM → Foundry):** APIM chiama l'agente con la **propria managed identity**, a cui è assegnato il ruolo **Foundry Agent Consumer** sull'agente (o sul progetto).
- **Gli utenti non hanno bisogno di ruoli su Foundry.** Insieme alla rete privata e all'accesso pubblico disabilitato, questo impedisce di aggirare il gateway.
- **Conseguenza:** Foundry vede come chiamante APIM, non l'utente. L'utente si ricostruisce tramite il correlation ID.
- **Consumi:** APIM legge dalla risposta i token **aggregati** dell'intera esecuzione dell'agente. Il dettaglio per singola chiamata al modello resta nel flusso A (o in APIM, se usato anche come AI Gateway). Le risposte in streaming richiedono una gestione dedicata.
- **Identità dell'utente verso i servizi a valle (OBO / identity passthrough):** è supportata solo da alcuni tool Foundry. Per servizi propri richiede in genere una nuova autenticazione dell'utente oppure soluzioni dedicate (es. token OBO emesso da APIM e passato all'agente). Va valutata caso per caso, perché influenza la scelta tra managed identity di APIM e inoltro del token utente.

## Estrazione e visualizzazione in Power BI

### Principio guida
**I dati di log si aggregano alla fonte (Kusto). I dati anagrafici si incrociano alla foce (modello semantico di Power BI).**

### Alla fonte (Log Analytics / Kusto)
- Filtri, estrazione dei campi JSON e **aggregazione** dei consumi, per esempio per utente, giorno, agente e modello. Le singole trace non arrivano in Power BI.
- **Registrazione degli attributi "al momento della chiamata"**, come dipartimento, Country e Organization presi dai claim del token tramite APIM. Così i consumi storici restano attribuiti al dipartimento in vigore quando sono avvenuti.

### Alla foce (modello semantico di Power BI)
- **Modello a stella:**
  - tabella dei fatti dei consumi, alimentata dai log;
  - tabella dimensione **Utente**, alimentata da Microsoft Graph (es. dipartimento attuale) e dal database aziendale (es. codice fiscale);
  - le due tabelle sono collegate da una chiave stabile (Entra objectId).
- **I dati personali (es. codice fiscale) non vengono mai scritti nei log.** Restano nel modello semantico, protetti con **sicurezza a livello di riga e di colonna/oggetto (RLS/OLS)**.
- Fonti con frequenze di aggiornamento diverse (log continui, anagrafiche poco variabili) si aggiornano in modo indipendente.
- Se serve lo storico delle variazioni anagrafiche, la dimensione Utente lo gestisce (SCD tipo 2).

### Pipeline consigliata
1. **Log Analytics:** summary rules e/o Data Export verso **Microsoft Fabric** (Eventhouse/Lakehouse) o Azure Data Explorer.
2. **Anagrafiche:** caricamento dei dati da Microsoft Graph e dal database aziendale in Fabric tramite pipeline.
3. **Modello semantico:** modello a stella con RLS/OLS, su cui si costruiscono i **report Power BI**.

> Il collegamento diretto di Power BI a Log Analytics è possibile, ma ha limiti di volume e di frequenza di aggiornamento. È adatto solo a prototipi o a volumi contenuti.

| Elaborazione | Dove |
|---|---|
| Filtri, parsing JSON, aggregazione dei token | Alla fonte (Kusto) |
| Attributi da registrare al momento della chiamata (dipartimento, Country, Organization dal token) | Alla fonte (APIM) |
| Anagrafiche e dati personali (dati Graph aggiornati, codice fiscale) | Alla foce (modello semantico, RLS/OLS) |

## Sicurezza e governance
- I flussi A e (opzionalmente) B possono contenere **dati sensibili** (prompt e risposte).
- Raccomandazioni:
  - controllo degli accessi a livello di tabella o di risorsa;
  - retention differenziata per i dati sensibili;
  - sampling disattivato sui dati usati per audit e chargeback;
  - abilitazione dei contenuti sensibili solo dove serve davvero;
  - nessun dato personale anagrafico (es. codice fiscale) nei log: va gestito solo nel livello di reporting, con RLS/OLS;
  - accesso agli agenti consentito solo tramite APIM (rete privata e principio del minimo privilegio).

## Benefici
- **Visibilità end-to-end** di ogni interazione utente → agente → modello.
- **FinOps:** chargeback e showback dei token per utente, dipartimento, Country e Organization.
- **Audit e compliance:** tracciabilità completa delle chiamate.
- **Operatività:** diagnosi più rapida di errori e latenze grazie alla correlazione tra flussi.
- **Reporting:** dashboard Power BI arricchite con dati anagrafici, senza esporre dati personali nei log.

## Prossimi passi
1. Definire la posizione di APIM (davanti agli agenti e/o come AI Gateway).
2. Definire la strategia dei workspace (unico o separati) e il modello di accesso.
3. Standardizzare la propagazione del correlation ID e degli attributi di business.
4. Configurare logging e metriche in APIM e Foundry.
5. Valutare i requisiti di identità verso i servizi a valle (OBO / identity passthrough).
6. Realizzare la pipeline di dati verso Fabric e il modello semantico Power BI (fatti + dimensione Utente, RLS/OLS).
7. Realizzare query e dashboard di correlazione e di chargeback.
