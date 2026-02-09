# CITE Equity AI Architecture: LATA Trial Case Study

## Executive Summary
This document details the architecture and capabilities of the CITE Drop-Off Prediction system, enhanced for the **LATA Trial (NCT05154747)**. The system now incorporates deep equity analysis, structural barrier identification, and protocol-aware simulation to support trial retention in low-resource settings across Kenya, South Africa, Uganda, and Zimbabwe.

---

## 1. FHIR-Anchored Simulation
The core of our enhanced data generation pipeline is anchored in the **FHIR (Fast Healthcare Interoperability Resources)** standard. By directly parsing the trial protocol (`NCT05154747.fhir.json`), we ensure that our synthetic data mirrors the real-world complexity of the LATA trial.

### Data Fidelity
-   **Protocol Awareness**: Visit cadences (Every 8 weeks) are derived directly from the FHIR `PlanDefinition`.
-   **Site Realism**: Participants are distributed across 5 actual trial sites (`SITE-001` to `SITE-005`) mapped to their respective countries.
-   **Demographic Alignment**: Data includes realistic distributions for age, sex, and local languages (Swahili, Zulu, Shona, Luganda).

### Architecture Diagram
```mermaid
graph TD
    FHIR[NCT05154747.fhir.json] --> parser[LATA Dataset Generator]
    parser --> CSV[lata_participants.csv]
    parser --> JSON[lata_participants.json]
    JSON --> Seeder[Database Seeder]
    Seeder --> DB[(PostgreSQL)]
    DB --> API[FastAPI Backend]
    API --> Intervention[Intervention Engine]
    Intervention --> UI[React Frontend]
```

---

## 2. Deep Equity Analysis
We have expanded the data model to track **Structural Barriers** separately from **Behavioral Disengagement**. This allows for more targeted interventions.

### Key Metrics
1.  **Access Tier**: Categorizes participants by their connectivity infrastructure.
    -   `has_phone`: Full connectivity.
    -   `shared_phone`: Limited access, requires specific contact windows.
    -   `no_phone`: Disconnected, requires physical outreach.
2.  **Barrier Index (0-100)**: A composite score of structural challenges (distance to clinic, transportation cost, economic instability). High scores indicate a need for logistic support (e.g., transport vouchers) rather than behavioral nudges.
3.  **Disengagement Risk**: Matches the traditional "propensity to drop out" but isolates behavioral factors (missed visits, lack of motivation).
4.  **Connectivity Bias**: The system actively monitors model performance across Access Tiers to ensure `no_phone` participants are not systematically misclassified.
5.  **Structural Integrity Monitoring**:
    -   **Distance Decay**: Visualizes how risk increases with distance from the clinic, flagging transport voucher needs.
    -   **Cultural Alignment**: Measures the impact of language mismatch between participant and site staff.

---

## 3. Actionable Intelligence: The Intervention Engine
The CITE system moves beyond prediction to prescription. The **Intervention Engine** maps risk profiles to specific, culturally appropriate actions.

### Logic Matrix
| Condition | Intervention | Owner | Reason |
| :--- | :--- | :--- | :--- |
| **No Phone** + High Risk | **Dispatch Field Worker** | Field Team | High risk with no digital reach. Direct contact required. |
| **Shared Phone** | **SMS + Call Window** | Call Center | Respects shared device privacy & availability. |
| **High Barrier Index** (>60) | **Transport Voucher** | Social Services | Structural financial barrier identified. |
| **Language Mismatch** | **Assign Translator** | Site Coordinator | Content must be localized to be effective. |

---

## 4. Frontend Capabilities
The User Interface has been tailored to surface these insights immediately to Study Coordinators.

### Site Dashboard
-   **Stratification**: Filters allow drill-down by Country -> Site -> Language -> Access Tier.
-   **Risk Split Analysis**: A specialized scatter plot visualizes **Barrier Index vs. Disengagement Risk**, helping coordinators decide between logistical support vs. engagement campaigns.

### Participant Detail Drawer
-   **Recommendations Card**: Directly displays the highest priority intervention (e.g., "Dispatch Field Worker") with a clear reason ("No Phone Connectivity"), reducing cognitive load for coordinators.

### Equity Dashboard
-   **Connectivity Bias Chart**: A bespoke audit tool that compares AUC and False Negative Rates across `has_phone` vs `no_phone` cohorts, ensuring the AI remains fair to the most vulnerable participants.
