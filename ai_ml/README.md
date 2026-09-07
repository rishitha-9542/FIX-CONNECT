# FixConnect - AI / ML Module Architecture (Phase 3 Preparation)

> [!WARNING]
> **STRICT PHASE 2 BOUNDARY**:
> AI and Machine Learning models are **NOT IMPLEMENTED IN PHASE 2**.
> No external AI APIs (Gemini, OpenAI, OpenRouter) or local ML models are loaded or active.
> AI/ML implementation is strictly reserved for **PHASE 3**.

---

## 1. Phase 3 Scope Overview

In Phase 3, FixConnect will integrate local, on-premise NLP and ML algorithms:

1. **Local NLP Problem Classifier**:
   - Classifies customer natural language problem descriptions (e.g. *"Washing machine is ON but water is not coming inside"*) to target device category, detected symptom, and root cause severity.
2. **Skill Extraction Engine**:
   - Extracts required technician competencies from complaint descriptions (e.g. PCB repair, solenoid replacement).
3. **Smart Technician Recommendation Enhancement**:
   - Replaces or augments the Phase 2 algorithmic multi-factor scoring with a machine learning model trained on technician performance, travel time, and job completion history.

---

## 2. Phase 2 Architecture Readiness

The Phase 2 database schema and backend architecture already provide full support for Phase 3:
- **`device_categories`**, **`problems`**, **`solutions`** tables store symptoms, possible causes, basic DIY checks, and suggested solutions.
- **`RecommendationService`** exposes a clean interface (`rank_technicians`) where ML ranking weights can be plugged in seamlessly.
- **`Problem` model** includes structured severity levels (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`).
