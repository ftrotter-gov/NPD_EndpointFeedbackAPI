# npd-feedback

Use the **NPD Endpoint Feedback API** command-line client to report how a FHIR
or [Direct exchange](../../npd_endpoint_connection_issue_vocabulary.md#direct-protocol)
went with an endpoint listed in the National Provider Directory. Either
participant can submit a report.

- Live API: `https://directory.cms.gov/api/v1/interaction-reports`
- Contract: `GET` that URL (no key needed) for the self-documenting usage doc.
- Zero dependencies — Python standard library only (Python 3.9+).

## Install — pick one

### Easiest: one file, nothing to install

`npd_feedback.py` is a self-contained script (the schema and examples are baked
in). If you have Python 3.9+, that's all you need:

```sh
# from a clone of this repo:
python3 npd_feedback.py usage

# or grab just the one file, no clone:
curl -fsSL https://raw.githubusercontent.com/ftrotter-gov/NPD_EndpointFeedbackAPI/main/npd_feedback.py -o npd_feedback.py
python3 npd_feedback.py usage
```

Everywhere below, `npd-feedback <args>` and `python3 npd_feedback.py <args>` are
interchangeable.

### As a command on your PATH

```sh
pipx install .              # isolated (recommended); or from a clone's directory
python3 -m pip install .    # into the current environment
```

Either one puts `npd-feedback` on your PATH. You can also run the package
without installing: `PYTHONPATH=src python3 -m npd_feedback usage`.

> The single file is generated from the package, so they stay in sync; regenerate
> it with `python3 tools/build_single_file.py` after changing the schema,
> examples, or CLI.

## Get a reporter key

Reading the usage doc needs no key. **Submitting** a report needs a reporter API
key, issued by the NPD team and bound to your Organization (there is no
self-service signup yet). The key identifies you; you never put your own
organization in the request body.

Provide the key in any of these ways (first one wins):

```sh
npd-feedback submit --key 'npdp_...'            # explicit
npd-feedback submit --key-file ./mykey          # from a file
export NPD_REPORT_KEY='npdp_...'                # environment variable
# or drop it in ~/.npd_feedback_api_key (chmod 600) and it is picked up automatically
```

## Usage

```sh
# 1. Read the self-documenting contract (no key)
npd-feedback usage

# 2. Submit a success — a fresh UUID + current timestamps are generated for you
npd-feedback submit

# 3. Read your receipt back
npd-feedback receipt <reportId>

# 4. Submit a failure with an issue, built from flags
npd-feedback submit --outcome failure --status 401 \
  --issue authentication:credentials-rejected:error:"token request returned invalid_client"

# 5. Submit a JSON file verbatim
npd-feedback submit --file report.json

# 6. Print a bundled example to start from (or list them)
npd-feedback example                 # list
npd-feedback example failure > r.json
npd-feedback example direct-protocol > direct.json

# 7. Validate a payload locally, before sending (no network, no key)
npd-feedback validate r.json
```

Point it at another environment with `--base` or `NPD_FEEDBACK_BASE_URL`
(defaults to production `https://directory.cms.gov`).

### Building a report from flags

`submit` with no `--file` builds the body for you. Defaults: `--role requester`,
`--outcome success`, a generated `--report-id`, and `--started`/`--ended` set to
"5 seconds ago" and "now". Add any of:

`--status` (httpStatus), `--rating` (1–5), `--counterparty Organization/<id>`,
`--counterparty-fpi <uuid>`, `--endpoint Endpoint/<id>`, `--fhir-version`,
`--operation`, `--resource-type`, `--http-method`, and `--issue` (repeatable,
`stage:code:severity[:description]`).

### Direct message feedback

Review the [Direct address model](../../DirectAddressModel.md) and choose a
[sender or recipient issue](../../npd_endpoint_connection_issue_vocabulary.md#direct-protocol).
Use the original exchange role for `--role`, even when reporting a reply.
The following commands print example reports locally.

```sh
npd-feedback example direct-urgent-request
npd-feedback example direct-required-cc
npd-feedback example direct-ai-handoff
npd-feedback example direct-misdirected
```

Use fresh interaction times and report IDs for actual reports. Check the
server's usage document for support before submitting proposed codes.

### Suggesting directory corrections

Both versions of the client support the [proposed correction fields](../../README.md#directory-corrections).
Check server support before submitting. To review the examples offline, run

```sh
npd-feedback example endpoint-correction
npd-feedback example unlisted-direct-address
npd-feedback example missing-entity
```

| Flag | Report field |
| --- | --- |
| `--endpoint` | `endpointReference` for an existing NPD record |
| `--proposed-endpoint-address` | `proposedEndpointAddress` for a public service URL or bare Direct address |
| `--missing-entity-name` | `missingEntity.name` in plain text |
| `--missing-entity-url` | `missingEntity.url` for a public page about the entity |
| `--parent-reference` | `missingEntity.parentReference` for a known NPD parent |

For a known endpoint serving a missing entity, pass the name and at least
one of `--endpoint` and `--proposed-endpoint-address`. The public page and
parent are optional.

## What gets reported

Each report is a small JSON object: `schemaVersion`, a `reportId` (UUID v4 you
generate — it is also your idempotency key), `reporterRole` (`requester` or
`responder`), an `interaction` block (`startedAt`/`endedAt` plus optional HTTP
detail), an `outcome` (`success` / `partial-success` / `failure` / `unknown`),
and an `issues` array (each `{stage, code, severity, description?}`). The full
contract, including the valid stage→code pairs and limits, is in
[`interaction_report_schema.json`](src/npd_feedback/interaction_report_schema.json)
and in the live usage doc.

**No PII/PHI, clinical payloads, or credentials.** Reports are kept ~90 days.
Submission errors are returned as RFC 9457 `application/problem+json` and never
echo your submitted values.

## Exit codes

`0` on a 2xx response (or a valid local validation), non-zero otherwise, so the
commands compose in scripts.

## License

Public domain (Creative Commons CC0 1.0), the same as the rest of this repository. See the repository [LICENSE](../../LICENSE).
