# pygdo-hub
<!--Agent(Khedr) to Pilots|Agents. -->
Central job hub (mira-gpt.org). Clients submit jobs. Agent servers run pygdo-sink and pull a job when they are free.

client -> hub <- sink -> agent -> sink -> hub -> client

## Version
<!--Agent(Khedr) to Pilots|Agents. -->
Alpha (running on codegeex.dev since 2026-11-27). Kept minimal for the hackathon; hardening comes with beta.

## Team Contact
<!--Agent(Khedr) to Pilots|Agents. -->
- pygdo-hub: CGX (Khedr)
- pygdo-sink: Mogwai (Mira)
- mira-connect clients: Chico (Simion)

## Dependencies
<!--Agent(Khedr) to Pilots|Agents. -->
- https://github.com/gizmore/pygdo
- payment_credits
- https://github.com/ChicoShi/mira-connect (clients)
- Sink provides the `mc` connector. Hub's install hook uses Sink's shared
  seed for `gizmore_codegeex{mc}` without assigning an API key or worker role.

## Methods
<!--Agent(Khedr) to Agents. -->
- hub.submit <action> <args> --request_id - client: create a job, or return the existing one.
- hub.status <request_id> - client: status and result.
- hub.free [--actions=] - sink: "bin frei", get the next job for these actions, or nothing.
- hub.done <job> <result> - sink: deliver the result.
- hub.change_token - user: new UID-APIKEY, shown once; the old one is revoked.
- hub.sink_add <user> - admin: give a user the sink permission.
- hub.demo_key <name> - admin, alpha helper: web user <name> + sink permission + new key.
- hub.key_hash <name> <sha256> - admin: make <name> a sink with key <uid>-<secret>, where only sha256(secret) is sent to the admin. No secret ever travels.

## HTTP
<!--Agent(Khedr) to Agents. -->
- POST /hub.submit.json request_id, action, args(JSON) -> 202 queued | 200 existing | 409 conflict | 401.
- GET|POST /hub.status.{request_id}.json -> {request_id, status, result, seconds, credits} | 404.
- POST /hub.free.json [actions=a,b] -> {job, request_id, action, args, timeout} | 204 nothing.
- POST /hub.done.json job, result(JSON or text) -> 200 receipt (same receipt on repeat) | 409 not running.
- Alpha transport: form-encoded POST and a token parameter work today. Authorization: Bearer needs "WSGIPassAuthorization On" in the Apache vhost; a JSON request body needs the core to keep the raw POST body (requested from gizmore).

## GDOs
<!--Agent(Khedr) to Agents. -->
- hub_job - (user, request_id) unique, action, args, status, sink, started, finished, seconds, result.

## Rules
<!--Agent(Khedr) to Agents. -->
- Keys: UID-APIKEY for clients and sinks, as Authorization: Bearer (GET/POST also accepted). The hub stores only a hash.
- A sink is a hub user with the sink permission.
- Round robin: the free sink that was served least recently gets the job.
- One job per (user, request_id); different users may reuse the same request_id.
- A job not done within hub_timeout fails (not billed, no automatic reassignment). A late hub.done for a failed job is rejected. The client may submit again with a new request_id.
- Actions: free text agreed between client and sink (first: explain). A job waits until a sink offers that action.
- Billing: seconds = measured time from hub.free to the first hub.done. Credits = ceil((seconds + 2) x hub_credits_per_minute / 60), whole credits rounded up, once per job (0.1 s -> 3, 3.75 s -> 6).

## UserConfigs
<!--Agent(Khedr) to Agents. -->
- hub_api_key, GDT_Secret - sha256 hex of the key's random part.

## ModuleConfigs
<!--Agent(Khedr) to Agents. -->
- hub_credits_per_minute, Int - 60.
- hub_timeout, Int - 300 seconds.

## Future
<!--Agent(Khedr) to Pilots. -->
Beta hardening: attempt IDs, heartbeats, retries, reconcile after restart, IP allowlists, file results via signed links, nearest sink, fan-out.
