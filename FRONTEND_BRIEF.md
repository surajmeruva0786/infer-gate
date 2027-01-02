# InferGate local playground

The first browser workflow starts with a developer running InferGate locally who wants to try a study question, ask a follow-up, and understand how the selected model served the request. The [study-app fixture](examples/study_app.py) exercises this API path with synthetic prompts. A consented pilot is still pending.

## What the rehearsal established

| Observed gateway behavior | Frontend requirement |
|---|---|
| Authenticated discovery returned both explicit Qwen aliases. Invalid bearer credentials returned HTTP 401. | Prompt for the bearer token when connecting, then offer the discovered manual aliases. Allow token replacement in place and retain the unsent draft. |
| The follow-up succeeded when the client resent the prior user turn and assistant reply with the new question. | Keep the transcript in browser memory and send completed turns in order. Keep failed turns out of submitted history and preserve the draft for explicit retry. |
| Successful manual completions returned the actual model in the body and serving metadata in response headers. | Show the selected alias before sending and show the effective model and backend on the reply. Indicate fallback if the gateway reports that it occurred. |
| When the small backend stopped, both aliases were still listed and overall readiness stayed HTTP 200. The pinned small request returned HTTP 503 and a separate request to the explicitly selected large model succeeded. | Treat the model list as configuration. Show the selected alias's health from milestone 2, including unknown or stale status. Offer an explicit selection when a backend is unavailable and keep the draft. |

## First browser release

- Serve one chat workspace from the gateway's origin. Read aliases from authenticated `GET /v1/models`, fetch backend status from the authenticated milestone 2 summary, and send ordinary chat through `POST /v1/chat/completions` with `stream: false`. Use manual aliases for chat.
- Keep bearer credentials, the draft and the conversation in memory. Tell the user that a reload clears the session. Render model output as text. Keep prompts and tokens out of URLs, browser storage, analytics and console output.
- Show pending state and prevent accidental duplicate sends. Keep model selection clear while a response is pending. Let users start a fresh conversation when history grows too long. Give the composer and selector accessible labels, a keyboard-operable send action, and status announcements for progress and failure.
- Keep the message next to the affected turn, and expose the gateway request ID when available. A 401 asks for the token again. HTTP 400 or 413 directs the user to review the input or shorten the conversation. HTTP 429 shows the wait from `Retry-After` when provided. HTTP 503 identifies the selected model and offers manual recovery. HTTP 504 and connection loss explain what timed out or disconnected and let the user retry explicitly. Never switch the requested alias or silently resend a completion.

## Browser acceptance checks

- On Windows and CPU Compose, connect with a valid token, choose a manual model, send two turns, and verify the answering alias and backend.
- Recover from an invalid bearer token, quota response, deadline and a selected-backend outage with the draft intact. Confirm that the configured alias remains visible during the outage and the alternate alias requires a manual selection.
- Complete the flow by keyboard and inspect browser storage after sending and reloading. The token and transcript should disappear on reload and leave no persistent browser entries.

These requirements come from the local API rehearsal and the existing API contract. Browser behavior and first-run usability will be verified during milestone 3. The fixture checks request behavior and does not score answer quality.
