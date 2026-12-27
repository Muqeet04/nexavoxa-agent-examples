# NexaVoxa | Agent update example repair

[One-page review](NexaVoxa-review.pdf) · Muqeet Mahmood · Independent documentation fix

The [API reference](https://nexavoxa.com/help/api-reference) describes
`PATCH /v1/agents/{agent_id}` as returning the updated agent. The OpenAPI
2026-09-01 example instead reuses the GET response. The same mismatch appears
in the [Postman collection](https://nexavoxa.com/help/nexavoxa.postman_collection.json)
under Agents → Update an agent. A developer building a mock from that saved
response would see the previous values even after a successful update.

| Field | Request | Saved 200 | Corrected 200 |
|---|---|---|---|
| max_duration_secs | 900 | 600 | 900 |
| tts.voice | coral | ash | coral |
| privacy.redaction | full | pci | full |
| welcome_message | New greeting | Previous greeting | New greeting |

## Reproduce offline

Download the JSON from **Download OpenAPI Document as JSON** on the API reference
and the linked public Postman collection. Save them as spec.json and collection.json.
Use Python 3.10+ with no packages. No API key or live calls are needed.

    python3 -m unittest -v
    python3 repair.py spec.json --output spec-fixed.json
    python3 repair.py collection.json --output collection-fixed.json
    python3 repair.py spec-fixed.json
    python3 repair.py collection-fixed.json

Omitting --output checks only and exits 1 on discrepancies. Output files must
be new. Use the public documentation exports only. Do not commit local exports
or credentials. The script checks only the four listed fields and expects this
example structure. Postman uses the request paired with its saved response.

## Verification and upstream suggestion

Both public exports had four mismatches before and zero afterward. I compared
the parsed documents to check that the other operations, requests, nested
settings and error responses stayed unchanged. Both corrected examples matched.
Seven local unit tests also cover null greetings, ambiguous responses and repeat runs.

For the upstream source, build the PATCH success example from a copy of the
GET example with the sample edits applied key by key, then regenerate Postman.
Keep the existing GET example intact. Add a comparison during generation
because schema validation alone can accept either set of values.

This targeted fix changes documentation examples only. No production calls,
agent settings or customer records were accessed or modified.
