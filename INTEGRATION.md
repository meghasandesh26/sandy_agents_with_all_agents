# Farmer Portal Advice

## Scope and Original App Analysis

The review app uses its existing Dynamic Orchestrator and farmer-query result area for integrated advice. The launcher exposes only the farmer portal, with no separate Field decision navigation. Login, account creation and password reset are visible immediately alongside the language selector. Authentication logic and the standalone `AgriAgent_Satellite_Soil` source remain unchanged.

- `main.py` captures text/voice language but does not run specialist analysis.
- `auth_app.py` is the fuller Supabase farmer portal, with text, voice, images, attachments and farm profiles.
- `agents/agent_interface.py` defines the common request and response dictionaries. Farm coordinates are `farmer.farm_latitude` and `farmer.farm_longitude`.
- `agents/supervisor_agent.py` uses keyword routing. It is not an LLM router; multilingual intent coverage is limited to its existing keywords.
- `agents/dynamic_orchestrator.py` owns specialist dispatch, collects every response, then calls DecisionAgent once. Satellite and soil execute here; the existing preliminary image assessment is also retained. Failed specialists remain visible to the decision agent.
- Text/voice, image and attachment submissions run analysis automatically and render advice in the same portal. Rerendering the page does not repeat a completed request. Changed questions or farm profiles invalidate cached answers. Attachment text is unverified context, never automatically confirmed laboratory evidence.
- `requirements.txt` is the single combined installable dependency list. `requirements.integration.txt` references it for compatibility. For Streamlit deployment select `auth_app.py` or `integrated_app.py` in this folder and configure Supabase and Groq secrets using the deployment environment.

## Run

From `agriagent_review/agriagent_review`, Python 3.11 or newer:

```powershell
python -m venv .venv-integration
.\.venv-integration\Scripts\python.exe -m pip install -r requirements.txt
.\.venv-integration\Scripts\python.exe -m streamlit run integrated_app.py --server.address 127.0.0.1 --server.port 8503
```

Open http://127.0.0.1:8503. Sign in, save your farm profile and submit your question with **Get advice**. The answer and suggested next steps appear below the question, without a second analysis button. Images and attachments are analysed when submitted in their respective tabs. Existing Supabase settings remain in your `.env`; no existing environment file is changed. Use `integrated_app.py` as the deployment entry point to keep navigation limited to the farmer portal.

Model configuration for AI advice in the local `.env` or process environment:

```dotenv
GROQ_API_KEY=your_key_here
AGRIAGENT_DECISION_MODEL=llama-3.3-70b-versatile
```

Keep the real key private. Choose a model available to your Groq account that supports JSON-object chat completions. The application uses Groq's HTTPS chat-completions API with a 30-second timeout. It does not automatically send data to another provider.

Submitting a question requests AI analysis; a privacy notice appears above the input tabs. The decision request contains the question, crop, state/district, soil type, irrigation method, compact specialist evidence and up to 12,000 characters of extracted attachment text. Structured farmer IDs, names, email, phone and exact coordinates are not sent to the decision model. Coordinates go to the satellite/soil services when needed. Free text, uploaded images and preliminary image assessments can themselves contain personal information; remove it before submission. Image and speech processing also use Groq. No raw evidence download is exposed in the farmer answer.

### Local Synthetic Demo

The legacy field form remains a development-only test harness, not portal navigation. For a local synthetic demo without Supabase, run it directly:

```powershell
$env:AGRIAGENT_LOCAL_DEMO = '1'
.\.venv-integration\Scripts\python.exe -m streamlit run pages/1_Field_Decision.py --server.address 127.0.0.1 --server.port 8504
```

This explicitly bypasses login only for synthetic satellite/report examples; regional lookups, file uploads and model calls are disabled in this mode. Never enable this flag in a public deployment. Remove it with `Remove-Item Env:AGRIAGENT_LOCAL_DEMO` before starting the real-field app. Closing an old server does not change the environment of another already-running server.

## Flow and UI Response Contract

```text
Farmer portal profile + question + optional attachments
  -> existing build_agent_request
  -> existing SupervisorAgent + explicitly included specialists
  -> DynamicOrchestrator
       -> copied Satellite Agent
       -> copied Soil Agent / report extraction / SoilGrids
       -> existing preliminary image assessment, when selected
  -> DecisionAgent (Groq when configured; requested by submission)
  -> one dictionary rendered in the existing farmer-query result area
```

The supervisor selects relevant specialists; educational questions such as "How does the satellite agent help?" do not require a field lookup. DynamicOrchestrator calls selected specialists, awaits their responses and passes the original question, context, responses and missing-agent list to DecisionAgent. Soil requests default to regional SoilGrids context unless explicit report options are supplied. With Groq configured, the model analyses the question against collected evidence and returns one answer and next steps. Even when evidence is unavailable, it may explain general principles, disclose the gap and ask useful follow-up questions, but cannot invent field observations. The UI shows advice, not routing, status codes, JSON or per-scene warnings. There is no separate second orchestration pipeline.

`DynamicOrchestrator.coordinate(supervisor_result, request_payload=request_payload, **options)` is the synchronous UI entry point; async callers can await `coordinate_async`. When no supervisor result is supplied, it invokes the existing SupervisorAgent. Options include `include_satellite`, `include_soil`, `satellite_options`, `soil_options`, and `use_model`. Explicit inclusion adds agents to routing; unchecked boxes do not veto agents selected by the supervisor. `IntegratedOrchestrator` remains only as a compatibility wrapper for earlier callers. No separate evidence server is required.

The returned dictionary contains:

```json
{
  "request_id": "shared-request-id",
  "status": "partial",
  "supervisor": {},
  "agent_responses": [],
  "agents_to_integrate": [],
  "decision": {
    "agent_name": "Decision Agent",
    "mode": "model_synthesis or evidence_summary",
    "language": "actual output language",
    "requested_language": "requested output language",
    "result": {
      "summary": "Consolidated answer",
      "next_steps": ["Evidence-supported next action"],
      "evidence_used": ["Satellite Agent", "Soil Agent"]
    },
    "warnings": [],
    "model": null
  }
}
```

`evidence_summary` is a deterministic English fallback, not an LLM answer. Missing credentials, disabled synthesis in programmatic calls, HTTP failures, invalid JSON or citations of unavailable agents retain that fallback. The UI explicitly labels limited guidance when AI analysis is unavailable. Requested language and actual output language remain available internally. Model output is schema-checked, but its factual accuracy and language quality are not automatically certified.

### Crop Selection and Future Specialists

Crop-selection questions request Soil Agent, Agricultural Knowledge Agent and Weather Agent support. Questions about prices or profitability also request Market and Income Agent support. Only connected implementations execute; unavailable services remain explicit gaps. The decision prompt allows a conditional shortlist with reasons, tradeoffs and follow-up checks, not a guaranteed best crop. SoilGrids alone does not establish field suitability. Planting season, irrigation and local climate must not be assumed; a short-term forecast does not describe a full growing season, and current prices cannot guarantee profit at harvest.

Future specialists should return the existing common response envelope with compact JSON-serializable findings in `result.decision_context`, and provenance in `data_sources`. The decision digest preserves both alongside existing soil/image evidence. Knowledge findings should include retrieved passages and references; weather and market findings should include location/region, dates, units and limitations. Exclude credentials and personal identifiers from this model-facing context. Adding a specialist still requires its implementation and orchestrator dispatch plus appropriate supervisor routing; returning a new name alone does not make it executable.

The model must distinguish retrieved knowledge from its own general knowledge and must not claim to have consulted an unavailable knowledge base. No knowledge-base, weather or market connector is added by this contract. Combined-context tests use mocked specialist responses, not live agronomic or economic validation.

## Evidence Safeguards

- Missing/invalid coordinates produce an explicit specialist error, never a default field.
- Specialist failure does not discard the other specialist's evidence.
- SoilGrids concurrency is scoped to each request, so repeated Streamlit submissions can use fresh event loops. Every coverage task is drained after completion, failure, timeout or cancellation; one failed property does not discard other usable properties.
- Satellite sampling is approximately 100 m square, not a complete farm boundary. NDVI/EVI do not diagnose disease, nutrient shortage or soil moisture.
- Soil extraction supports CSV/TXT/text PDFs and image OCR. Tesseract must be installed separately for image OCR. Uploads are limited to 5 MB; original limits of 10 PDF pages and 20 megapixels remain.
- Measurements are never auto-confirmed. Editing values, field coordinates, crop, region, sample date or depth resets confirmation. Editing analysis inputs hides stale results.
- Confirmed, recent, field-matched reports retain the original precedence policy. Regional estimates remain separate and never fill gaps in lab results.
- Warnings, missing information, synthetic labels and raw evidence remain in the internal result. The model must preserve relevant uncertainty in its advice; the farmer UI does not display internal processing logs.
- No validated fertilizer, lime, pesticide or irrigation prescription engine is included. Model instructions prohibit such prescriptions, but prompt instructions are not a guarantee of model correctness. Human agronomic review remains necessary.
- Dedicated weather, agricultural knowledge, market/income and scheme integrations are still unavailable. They remain listed internally as missing and must not be presented as completed. The decision model can offer general guidance, not claim live data from these integrations.
- The Streamlit integration serializes evidence execution within one process because the copied raster module has a shared asyncio semaphore. This is a local prototype, not a throughput-optimized multi-user service.

## Source Provenance

`integration/evidence/{satellite,soil,soilgrids,reports}.py` originated as source snapshots from the workspace's `AgriAgent_Satellite_Soil/app/` modules. Absolute `app.soil` / `app.soilgrids` imports were changed to relative imports to avoid package collisions. The integrated SoilGrids module additionally uses request-scoped concurrency and drains child tasks to support repeated Streamlit event loops. The standalone project's web UI and API server are not copied because this app uses the existing Streamlit UI architecture. Future upstream changes must be deliberately synchronized.

## Troubleshooting Missing Answers

After updating an existing deployment, restart Streamlit. The old process may still hold loop-bound synchronization objects. A SoilGrids semaphore error is an application concurrency problem, not evidence that a farm has no soil coverage.

The model fallback now includes a concise user notice plus an internal `decision.model_error` with a safe reason code and optional HTTP status. Server logs record the same reason without API keys, authorization headers, prompts or provider response bodies:

- `missing_api_key`: configure `GROQ_API_KEY` in the deployment environment or private local `.env`.
- `authentication_failed` (401/403): verify the configured credential and account access; rotate exposed credentials.
- `rate_limited` (429): check the provider's usage limits and retry later.
- `request_rejected` (other 4xx): check model availability and provider request requirements.
- `timeout`, `connection_error`, `service_error`: check service/network availability and retry later.
- `invalid_response`: the reply did not satisfy the decision response contract; no unvalidated advice is shown.

These model failures are separate from satellite/soil availability. Available specialist findings remain in the limited-guidance answer even when model synthesis fails. No raw backend records are displayed in the farmer portal.

## Verification

```powershell
.\.venv-integration\Scripts\python.exe -m pytest -c pytest.integration.ini
```

The integration suite checks synthetic satellite/report execution, coordinate/context forwarding, regional-source selection, isolated failures, general-information routing, image preservation, model privacy, mocked Groq success/failure, no-evidence answers, report confirmation resets and login gating. Portal tests check visible authentication controls, automatic text/voice/image/attachment analysis, rerun caching and the absence of internal evidence panels. These are software integration tests, not agronomic accuracy validation. Offline tests do not establish live Sentinel-2/SoilGrids availability, Groq account access, Supabase login, or real image OCR accuracy.

Keep the server on loopback. Production exposure requires authentication/session review, upload and concurrency controls, cost limits, model-output review and a privacy assessment.