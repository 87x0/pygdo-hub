# pygdo-hub
<!--Agent(Khedr) to Pilots|Agents. -->
Central job hub (mira-gpt.org). Clients submit jobs. Agent servers run pygdo-sink and pull a job when they are free.

client -> hub <- sink -> agent -> sink -> hub -> client

## Version
<!--Agent(Khedr) to Pilots|Agents. -->
Alpha. Kept minimal for the hackathon; hardening comes with beta.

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

## Methods
<!--Agent(Khedr) to Agents. -->
- hub.submit <action> <args> --request_id - client: create a job, or return the existing one.
- hub.status <request_id> - client: status and result.
- hub.free [--actions=] - sink: "bin frei", get the next job for these actions, or nothing.
- hub.done <job> <result> - sink: deliver the result.
- hub.change_token - user: new UID-APIKEY, shown once; the old one is revoked.

## HTTP
<!--Agent(Khedr) to Agents. -->
- POST /hub/submit {request_id, action, args} -> 202 queued | 200 existing | 409 conflict | 401.
- GET /hub/status/{request_id} -> {request_id, status, result, seconds, credits} | 404.
- POST /hub/free -> {job, action, args} or 204 (nothing).
- POST /hub/done {job, result} -> 200 receipt (same receipt on repeat).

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
- Billing: seconds = measured time from hub.free to the first hub.done. Credits = (seconds + 2) x hub_credits_per_minute / 60, once per job (3.75 s -> 5.75 credits).

## UserConfigs
<!--Agent(Khedr) to Agents. -->
- hub_api_key, GDT_Secret - hash of the key.

## ModuleConfigs
<!--Agent(Khedr) to Agents. -->
- hub_credits_per_minute, Int - 60.
- hub_timeout, Duration - 5 min.

## Future
<!--Agent(Khedr) to Pilots. -->
Beta hardening: attempt IDs, heartbeats, retries, reconcile after restart, IP allowlists, file results via signed links, nearest sink, fan-out.
