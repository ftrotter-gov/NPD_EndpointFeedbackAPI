#!/usr/bin/env python3
"""NPD Endpoint Feedback API - single-file client.

No installation, no dependencies. Just Python 3.9+:

    python3 npd_feedback.py usage
    python3 npd_feedback.py submit --key 'npdp_...'
    python3 npd_feedback.py receipt <reportId>
    python3 npd_feedback.py example failure
    python3 npd_feedback.py validate report.json

Key resolution (first set wins): --key, --key-file, $NPD_REPORT_KEY, then
~/.npd_feedback_api_key if it exists. Base URL: --base, $NPD_FEEDBACK_BASE_URL,
else https://directory.cms.gov.

This file is generated from the npd-feedback package; see
https://github.com/ftrotter-gov/NPD_EndpointFeedbackAPI
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone
import urllib.error
import urllib.request

__version__ = "0.1.0"

# Directory suggestions shared by the packaged and standalone clients.

import re


def add_directory_arguments(parser):
    parser.add_argument("--proposed-endpoint-address", help="Suggested service URL or bare Direct address")
    parser.add_argument("--missing-entity-name", help="Public name of the missing entity or sub-entity")
    parser.add_argument("--missing-entity-url", help="Public webpage identifying the missing entity")
    parser.add_argument("--parent-reference", help="Known NPD parent, e.g. Organization/health-system")


def add_directory_fields(body, args):
    if args.proposed_endpoint_address is not None:
        body["proposedEndpointAddress"] = args.proposed_endpoint_address
    entity = {
        "name": args.missing_entity_name,
        "url": args.missing_entity_url,
        "parentReference": args.parent_reference,
    }
    supplied = {key: value for key, value in entity.items() if value is not None}
    if supplied:
        body["missingEntity"] = supplied


def validate_directory(body, schema):
    errors = []
    props = schema["properties"]
    definitions = schema["definitions"]
    issues = body.get("issues")
    codes = [i.get("code") for i in issues if isinstance(i, dict)] if isinstance(issues, list) else []

    def matches(value, rule):
        return isinstance(value, str) and re.fullmatch(rule["pattern"], value) is not None

    if "proposedEndpointAddress" in body:
        address = body["proposedEndpointAddress"]
        is_direct = matches(address, definitions["directAddress"])
        if "direct_address_exists_but_not_listed_in_directory" in codes:
            if not is_direct:
                errors.append("$.proposedEndpointAddress: expected a bare Direct address for this issue")
        elif not (is_direct or matches(address, definitions["webUrl"])):
            errors.append("$.proposedEndpointAddress: expected a service URL or bare Direct address")

    if "endpoint_exists_but_entity_not_listed_in_directory" in codes:
        if "missingEntity" not in body:
            errors.append("$.missingEntity: required for a known endpoint with an unlisted entity")
        if "endpointReference" in body:
            if not matches(body["endpointReference"], definitions["endpointReference"]):
                errors.append("$.endpointReference: expected Endpoint/<id>")
        elif "proposedEndpointAddress" not in body:
            errors.append("Provide endpointReference or proposedEndpointAddress for the known endpoint")

    if "missingEntity" in body:
        entity = body["missingEntity"]
        if not isinstance(entity, dict):
            return errors + ["$.missingEntity: expected an object"]
        fields = props["missingEntity"]["properties"]
        if entity.keys() - fields.keys():
            errors.append("$.missingEntity: unexpected field")
        if not isinstance(entity.get("name"), str) or not entity["name"].strip():
            errors.append("$.missingEntity.name: expected a nonblank public name")
        if "url" in entity and not matches(entity["url"], definitions["webUrl"]):
            errors.append("$.missingEntity.url: expected a public HTTP(S) URL without credentials, query or fragment")
        if "parentReference" in entity and not matches(entity["parentReference"], fields["parentReference"]):
            errors.append("$.missingEntity.parentReference: expected an NPD reference such as Organization/<id>")
    return errors


SCHEMA = json.loads(r"""
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "InteractionReport",
  "description": "NPD Endpoint Feedback API payload. Single source of the wire contract: the structure below plus the enums, formats, x-stageCodes pairing and x-limits.",
  "type": "object",
  "additionalProperties": false,
  "required": ["schemaVersion", "reportId", "reporterRole", "interaction", "outcome", "issues"],
  "properties": {
    "schemaVersion": { "type": "string", "enum": ["1.0"] },
    "reportId": { "type": "string" },
    "reporterRole": { "type": "string", "enum": ["requester", "responder"] },
    "counterpartyReference": { "type": "string" },
    "counterpartyFpi": { "type": "string" },
    "endpointReference": { "type": "string" },
    "proposedEndpointAddress": {
      "description": "Suggested public service URL or bare Direct address for review.",
      "anyOf": [{"$ref": "#/definitions/webUrl"}, {"$ref": "#/definitions/directAddress"}]
    },
    "missingEntity": {
      "type": "object",
      "additionalProperties": false,
      "required": ["name"],
      "properties": {
        "name": {
          "type": "string",
          "pattern": "\\S",
          "description": "Public name of the missing entity or sub-entity in plain text."
        },
        "url": {"$ref": "#/definitions/webUrl"},
        "parentReference": {"type": "string", "pattern": "^[A-Z][A-Za-z0-9]*/[A-Za-z0-9.-]+$"}
      }
    },
    "interaction": {
      "type": "object",
      "additionalProperties": false,
      "required": ["startedAt", "endedAt"],
      "properties": {
        "startedAt": { "type": "string" },
        "endedAt": { "type": "string" },
        "fhirVersion": { "type": "string" },
        "operation": { "type": "string" },
        "resourceType": { "type": "string" },
        "httpMethod": { "type": "string" },
        "httpStatus": { "type": "integer" }
      }
    },
    "outcome": { "type": "string", "enum": ["success", "partial-success", "failure", "unknown"] },
    "rating": { "type": "integer" },
    "issues": {
      "type": "array",
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": ["stage", "code", "severity"],
        "properties": {
          "stage": { "type": "string" },
          "code": { "type": "string" },
          "severity": { "type": "string", "enum": ["error", "warning", "information"] },
          "description": { "type": "string" }
        }
      }
    }
  },
  "definitions": {
    "webUrl": {
      "type": "string",
      "format": "uri",
      "pattern": "^https?://[a-zA-Z0-9](?:[a-zA-Z0-9-]*[a-zA-Z0-9])?(?:\\.[a-zA-Z0-9](?:[a-zA-Z0-9-]*[a-zA-Z0-9])?)*(?::[0-9]{1,5})?(?:/[^\\s?#\\\\]*)?$"
    },
    "directAddress": {
      "type": "string",
      "pattern": "^[^\\s@:/?#<>\\\\,;]+@[a-zA-Z0-9](?:[a-zA-Z0-9-]*[a-zA-Z0-9])?(?:\\.[a-zA-Z0-9](?:[a-zA-Z0-9-]*[a-zA-Z0-9])?)+$"
    },
    "endpointReference": {"type": "string", "pattern": "^Endpoint/[A-Za-z0-9.-]+$"}
  },
  "allOf": [
    {
      "if": {
        "properties": {
          "issues": {
            "contains": {
              "type": "object",
              "required": ["code"],
              "properties": {"code": {"const": "endpoint_exists_but_entity_not_listed_in_directory"}}
            }
          }
        }
      },
      "then": {
        "required": ["missingEntity"],
        "anyOf": [{"required": ["proposedEndpointAddress"]}, {"required": ["endpointReference"]}],
        "properties": {"endpointReference": {"$ref": "#/definitions/endpointReference"}}
      }
    },
    {
      "if": {
        "properties": {
          "issues": {
            "contains": {
              "type": "object",
              "required": ["code"],
              "properties": {"code": {"const": "direct_address_exists_but_not_listed_in_directory"}}
            }
          }
        }
      },
      "then": {"properties": {"proposedEndpointAddress": {"$ref": "#/definitions/directAddress"}}}
    }
  ],
  "x-stageCodes": {
    "directory-discovery": ["organization-not-found", "endpoint-missing", "directory-data-mismatch", "endpoint_exists_but_entity_not_listed_in_directory"],
    "documentation": ["documentation-missing", "documentation-unreachable", "documentation-inaccurate"],
    "connection": ["dns-failure", "tls-failure", "connection-refused", "timeout"],
    "authentication": ["credentials-rejected", "token-endpoint-unreachable"],
    "authorization": ["insufficient-scope", "organization-not-authorized", "identity-unverifiable"],
    "fhir-processing": ["unsupported-operation", "unsupported-fhir-version", "invalid-resource", "unexpected-response"],
    "direct-protocol": [
      "direct_incorrect_cc_requirements",
      "direct_required_copy_omitted",
      "direct_required_copy_failed",
      "direct_spam_sent",
      "direct_spam_received",
      "direct_delivery_unconfirmed",
      "direct_urgent_acknowledgment_overdue",
      "direct_suspected_prioritization_failure",
      "direct_confirmed_prioritization_failure",
      "direct_response_overdue",
      "direct_expected_response_not_received",
      "direct_review_overdue",
      "AI_ERROR_automated_response_loop",
      "AI_ERROR_unable_to_reach_human",
      "AI_ERROR_escalation_failed",
      "direct_lost_message",
      "direct_duplicate_processing",
      "AI_ERROR_undisclosed_ai_involvement",
      "direct_incorrect_operational_behavior_classification",
      "direct_message_improperly_discarded",
      "direct_no_accountable_human",
      "direct_address_exists_but_not_listed_in_directory",
      "direct_message_sent_but_not_accessible_to_physician",
      "structured-data-exchange-needed-only-document-provided",
      "direct_misdirected_communication",
      "direct_unsupported_communication_purpose",
      "direct_unusable_attachment"
    ],
    "record-content": ["records-retired", "record-conflation"],
    "service-operation": ["rate-limited", "service-unavailable"],
    "other": ["other"]
  },
  "x-limits": {
    "ratingMin": 1,
    "ratingMax": 5,
    "descriptionMaxLength": 1000,
    "issuesMaxItems": 50,
    "maxBodyBytes": 262144,
    "maxClockSkewSeconds": 300,
    "maxAgeDays": 30
  }
}
""")

EXAMPLES = json.loads(r"""
{
  "bad-stage-code": {
    "schemaVersion": "1.0",
    "reportId": "99999999-0000-4000-8000-000000000003",
    "reporterRole": "requester",
    "interaction": {
      "startedAt": "2026-12-09T15:00:00Z",
      "endedAt": "2026-12-09T15:00:04Z",
      "httpStatus": 200
    },
    "outcome": "failure",
    "issues": [
      {
        "stage": "connection",
        "code": "credentials-rejected",
        "severity": "error"
      }
    ]
  },
  "bad-uuid": {
    "schemaVersion": "1.0",
    "reportId": "not-a-uuid",
    "reporterRole": "requester",
    "interaction": {
      "startedAt": "2026-12-09T15:00:00Z",
      "endedAt": "2026-12-09T15:00:04Z",
      "httpStatus": 200
    },
    "outcome": "success",
    "issues": []
  },
  "direct-ai-handoff": {
    "schemaVersion": "1.0",
    "reportId": "12fcf15b-3315-4517-a83c-ebeca57e0bcb",
    "reporterRole": "requester",
    "counterpartyReference": "Organization/specialty-clinic",
    "endpointReference": "Endpoint/clinic-cardiology",
    "interaction": {
      "startedAt": "2026-12-23T14:00:00Z",
      "endedAt": "2026-12-23T14:25:00Z"
    },
    "outcome": "failure",
    "issues": [
      {
        "stage": "direct-protocol",
        "code": "AI_ERROR_automated_response_loop",
        "severity": "error",
        "description": "The AI repeatedly requested the same completed step and prevented us from finishing the exchange."
      },
      {
        "stage": "direct-protocol",
        "code": "AI_ERROR_unable_to_reach_human",
        "severity": "error",
        "description": "We followed the instructions to reach a person, but the AI repeatedly returned us to automated intake."
      }
    ]
  },
  "direct-misdirected": {
    "schemaVersion": "1.0",
    "reportId": "cf7036fd-31a4-4a66-b2e3-591519109513",
    "reporterRole": "responder",
    "counterpartyReference": "Organization/referring-practice",
    "endpointReference": "Endpoint/clinic-cardiology",
    "interaction": {
      "startedAt": "2026-12-23T14:00:00Z",
      "endedAt": "2026-12-23T14:25:00Z"
    },
    "outcome": "failure",
    "issues": [
      {
        "stage": "direct-protocol",
        "code": "direct_misdirected_communication",
        "severity": "error",
        "description": "The message reached this department but was intended for another practice."
      }
    ]
  },
  "direct-protocol": {
    "schemaVersion": "1.0",
    "reportId": "21f4be89-67a4-4b92-bd2c-99def3ac2c09",
    "reporterRole": "requester",
    "counterpartyReference": "Organization/org-b",
    "endpointReference": "Endpoint/direct-b",
    "interaction": {
      "startedAt": "2026-12-09T17:00:00Z",
      "endedAt": "2026-12-09T17:05:00Z"
    },
    "outcome": "failure",
    "issues": [
      {
        "stage": "direct-protocol",
        "code": "structured-data-exchange-needed-only-document-provided",
        "severity": "error",
        "description": "We requested structured clinical entries for import. The Direct message contained only a scanned PDF, so the import could not proceed."
      }
    ]
  },
  "direct-required-cc": {
    "schemaVersion": "1.0",
    "reportId": "62ea6c79-5523-49a0-925d-4e78bc952125",
    "reporterRole": "responder",
    "counterpartyReference": "Organization/referring-practice",
    "endpointReference": "Endpoint/clinic-cardiology",
    "interaction": {
      "startedAt": "2026-12-23T14:00:00Z",
      "endedAt": "2026-12-23T14:25:00Z"
    },
    "outcome": "partial-success",
    "issues": [
      {
        "stage": "direct-protocol",
        "code": "direct_required_copy_omitted",
        "severity": "error",
        "description": "We received the message and the sender confirmed that the required departmental copy was omitted."
      }
    ]
  },
  "direct-urgent-request": {
    "schemaVersion": "1.0",
    "reportId": "688967c8-0c2f-449b-956d-41595d3b8477",
    "reporterRole": "requester",
    "counterpartyReference": "Organization/specialty-clinic",
    "endpointReference": "Endpoint/clinic-cardiology",
    "interaction": {
      "startedAt": "2026-12-23T14:00:00Z",
      "endedAt": "2026-12-23T14:25:00Z"
    },
    "outcome": "failure",
    "issues": [
      {
        "stage": "direct-protocol",
        "code": "direct_urgent_acknowledgment_overdue",
        "severity": "error",
        "description": "We marked the request urgent. Only an automated receipt arrived before the deadline for human acknowledgment."
      },
      {
        "stage": "direct-protocol",
        "code": "direct_suspected_prioritization_failure",
        "severity": "information",
        "description": "We believe the message warranted faster attention and request a review of the priority it received."
      }
    ]
  },
  "discovery-failure": {
    "schemaVersion": "1.0",
    "reportId": "55555555-5555-4555-8555-555555555555",
    "reporterRole": "requester",
    "counterpartyFpi": "5e4c4d18-0725-58ce-9477-d8482ea11016",
    "interaction": {
      "startedAt": "2026-12-09T16:20:00Z",
      "endedAt": "2026-12-09T16:20:00Z"
    },
    "outcome": "failure",
    "issues": [
      {
        "stage": "directory-discovery",
        "code": "endpoint-missing",
        "severity": "error",
        "description": "The organization was located but no active endpoint record was published."
      }
    ]
  },
  "endpoint-correction": {
    "schemaVersion": "1.0",
    "reportId": "98a9aad6-3d2b-44c8-a5fc-48657c42b0d3",
    "reporterRole": "requester",
    "counterpartyReference": "Organization/example-payer",
    "endpointReference": "Endpoint/old-payer-api",
    "proposedEndpointAddress": "https://api.example.org/fhir",
    "interaction": {
      "startedAt": "2026-12-22T14:00:00Z",
      "endedAt": "2026-12-22T14:00:04Z"
    },
    "outcome": "partial-success",
    "issues": [
      {
        "stage": "directory-discovery",
        "code": "directory-data-mismatch",
        "severity": "warning",
        "description": "The listed address is out of date. The payer publishes the working service URL."
      }
    ]
  },
  "failure": {
    "schemaVersion": "1.0",
    "reportId": "22222222-2222-4222-8222-222222222222",
    "reporterRole": "requester",
    "counterpartyReference": "Organization/example-payer",
    "endpointReference": "Endpoint/example-fhir-base",
    "interaction": {
      "startedAt": "2026-12-09T15:05:00Z",
      "endedAt": "2026-12-09T15:05:03Z",
      "fhirVersion": "4.0.1",
      "operation": "search-type",
      "resourceType": "Practitioner",
      "httpMethod": "GET",
      "httpStatus": 401
    },
    "outcome": "failure",
    "rating": 2,
    "issues": [
      {
        "stage": "connection",
        "code": "tls-failure",
        "severity": "warning",
        "description": "Server presented an expired certificate."
      },
      {
        "stage": "authentication",
        "code": "credentials-rejected",
        "severity": "error",
        "description": "Client-credentials token request returned invalid_client."
      }
    ]
  },
  "future-timestamp": {
    "schemaVersion": "1.0",
    "reportId": "99999999-0000-4000-8000-000000000002",
    "reporterRole": "requester",
    "interaction": {
      "startedAt": "2027-01-01T00:00:00Z",
      "endedAt": "2027-01-01T00:00:05Z",
      "httpStatus": 200
    },
    "outcome": "success",
    "issues": []
  },
  "invalid-enum": {
    "schemaVersion": "1.0",
    "reportId": "99999999-0000-4000-8000-000000000001",
    "reporterRole": "requester",
    "interaction": {
      "startedAt": "2026-12-09T15:00:00Z",
      "endedAt": "2026-12-09T15:00:04Z",
      "httpStatus": 200
    },
    "outcome": "great",
    "issues": []
  },
  "missing-entity": {
    "schemaVersion": "1.0",
    "reportId": "68e16d26-38a2-4c12-afc4-97c2737fdb24",
    "reporterRole": "requester",
    "proposedEndpointAddress": "https://api.example.org/east/fhir",
    "missingEntity": {
      "name": "Example Health East Clinic",
      "url": "https://www.example.org/locations/east",
      "parentReference": "Organization/example-health"
    },
    "interaction": {
      "startedAt": "2026-12-22T14:00:00Z",
      "endedAt": "2026-12-22T14:00:04Z"
    },
    "outcome": "partial-success",
    "issues": [
      {
        "stage": "directory-discovery",
        "code": "endpoint_exists_but_entity_not_listed_in_directory",
        "severity": "warning",
        "description": "The endpoint serves the East Clinic. NPD lists its parent health system but has no entry for the clinic."
      }
    ]
  },
  "partial-success": {
    "schemaVersion": "1.0",
    "reportId": "33333333-3333-4333-8333-333333333333",
    "reporterRole": "responder",
    "counterpartyReference": "Organization/example-requester",
    "interaction": {
      "startedAt": "2026-12-09T15:10:00Z",
      "endedAt": "2026-12-09T15:10:08Z",
      "fhirVersion": "4.0.1",
      "operation": "search-type",
      "resourceType": "Organization",
      "httpMethod": "GET",
      "httpStatus": 200
    },
    "outcome": "partial-success",
    "rating": 4,
    "issues": [
      {
        "stage": "directory-discovery",
        "code": "directory-data-mismatch",
        "severity": "information",
        "description": "Directory listing address differed from the endpoint's own metadata."
      }
    ]
  },
  "responder": {
    "schemaVersion": "1.0",
    "reportId": "44444444-4444-4444-8444-444444444444",
    "reporterRole": "responder",
    "counterpartyReference": "Organization/example-requester",
    "endpointReference": "Endpoint/example-fhir-base",
    "interaction": {
      "startedAt": "2026-12-09T15:05:00Z",
      "endedAt": "2026-12-09T15:05:03Z",
      "fhirVersion": "4.0.1",
      "operation": "search-type",
      "resourceType": "Practitioner",
      "httpMethod": "GET",
      "httpStatus": 401
    },
    "outcome": "success",
    "issues": [
      {
        "stage": "authentication",
        "code": "credentials-rejected",
        "severity": "information",
        "description": "Presented credentials were not recognized, so the request was rejected as designed."
      }
    ]
  },
  "success": {
    "schemaVersion": "1.0",
    "reportId": "11111111-1111-4111-8111-111111111111",
    "reporterRole": "requester",
    "counterpartyReference": "Organization/example-payer",
    "endpointReference": "Endpoint/example-fhir-base",
    "interaction": {
      "startedAt": "2026-12-09T15:00:00Z",
      "endedAt": "2026-12-09T15:00:04Z",
      "fhirVersion": "4.0.1",
      "operation": "search-type",
      "resourceType": "Practitioner",
      "httpMethod": "GET",
      "httpStatus": 200
    },
    "outcome": "success",
    "rating": 5,
    "issues": []
  },
  "unlisted-direct-address": {
    "schemaVersion": "1.0",
    "reportId": "445d65d0-bd54-47bd-ba96-b55890a542c3",
    "reporterRole": "requester",
    "counterpartyReference": "Organization/example-practice",
    "proposedEndpointAddress": "referrals@direct.example.org",
    "interaction": {
      "startedAt": "2026-12-22T14:00:00Z",
      "endedAt": "2026-12-22T14:00:04Z"
    },
    "outcome": "partial-success",
    "issues": [
      {
        "stage": "direct-protocol",
        "code": "direct_address_exists_but_not_listed_in_directory",
        "severity": "warning",
        "description": "The practice publishes a Direct address on its website, but its NPD listing omits it."
      }
    ]
  }
}
""")


DEFAULT_BASE = "https://directory.cms.gov"
API_PATH = "/api/v1/interaction-reports"
KEY_ENV = "NPD_REPORT_KEY"
BASE_ENV = "NPD_FEEDBACK_BASE_URL"
DEFAULT_KEY_FILE = os.path.expanduser("~/.npd_feedback_api_key")

UUID_V4 = re.compile(r"\A[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\Z", re.I)
RFC_3339 = re.compile(r"\A\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})\Z")


def _schema():
    return SCHEMA


def now_z(offset_seconds=0):
    return (datetime.now(timezone.utc) + timedelta(seconds=offset_seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")


def base_url(args):
    return (args.base or os.environ.get(BASE_ENV) or DEFAULT_BASE).rstrip("/")


def _read_key_file(path):
    try:
        with open(os.path.expanduser(path)) as fh:
            return fh.read().strip()
    except OSError as exc:
        sys.exit("cannot read key file %s: %s" % (path, exc))


def resolve_key(args):
    if getattr(args, "key", None):
        return args.key.strip()
    if getattr(args, "key_file", None):
        return _read_key_file(args.key_file)
    env = os.environ.get(KEY_ENV)
    if env:
        return env.strip()
    if os.path.exists(DEFAULT_KEY_FILE):
        return _read_key_file(DEFAULT_KEY_FILE)
    return None


def require_key(args):
    key = resolve_key(args)
    if not key:
        sys.exit(
            "No API key found. Set $%s, pass --key, or --key-file "
            "(default %s). Reading the usage doc needs no key." % (KEY_ENV, DEFAULT_KEY_FILE)
        )
    return key


def call(method, url, key=None, body=None, timeout=30):
    headers = {"Accept": "application/json, application/problem+json"}
    data = None
    if body is not None:
        data = body if isinstance(body, (bytes, bytearray)) else json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if key:
        headers["X-API-Key"] = key
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read().decode("utf-8", "replace"), dict(resp.headers)
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace"), dict(exc.headers)
    except urllib.error.URLError as exc:
        sys.exit("network error: %s" % (exc.reason,))


def show(status, text, headers=None, raw=False):
    out = text
    if not raw:
        try:
            out = json.dumps(json.loads(text), indent=2)
        except ValueError:
            pass
    print(out)
    loc = (headers or {}).get("Location")
    if loc:
        print("# Location: %s" % loc, file=sys.stderr)
    print("# HTTP %s" % status, file=sys.stderr)
    return 0 if 200 <= status < 300 else 1


def _parse_time(value):
    if not (isinstance(value, str) and RFC_3339.match(value)):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)
    except ValueError:
        return None


def validate(body):
    if not isinstance(body, dict):
        return ["body must be a JSON object"]
    schema = _schema()
    props = schema["properties"]
    limits = schema["x-limits"]
    stage_codes = schema["x-stageCodes"]
    errors = validate_directory(body, schema)

    for key in schema["required"]:
        if key not in body:
            errors.append("missing required field: %s" % key)

    for field in ("schemaVersion", "reporterRole", "outcome"):
        allowed = props[field].get("enum")
        if field in body and allowed and body[field] not in allowed:
            errors.append("$.%s: must be one of %s" % (field, ", ".join(allowed)))

    rid = body.get("reportId")
    if isinstance(rid, str) and not UUID_V4.match(rid):
        errors.append("$.reportId: must be a canonical UUID v4")

    rating = body.get("rating")
    if rating is not None and (not isinstance(rating, int) or isinstance(rating, bool)
                               or not (limits["ratingMin"] <= rating <= limits["ratingMax"])):
        errors.append("$.rating: must be an integer from %s to %s" % (limits["ratingMin"], limits["ratingMax"]))

    inter = body.get("interaction")
    if isinstance(inter, dict):
        started, ended = inter.get("startedAt"), inter.get("endedAt")
        for field, value in (("startedAt", started), ("endedAt", ended)):
            if not (isinstance(value, str) and RFC_3339.match(value)):
                errors.append("$.interaction.%s: must be an RFC 3339 timestamp" % field)
        p_start, p_end = _parse_time(started), _parse_time(ended)
        if p_start and p_end:
            now = datetime.now(timezone.utc)
            skew = timedelta(seconds=limits["maxClockSkewSeconds"])
            if p_end < p_start:
                errors.append("$.interaction.endedAt: must not precede startedAt")
            if p_start > now + skew or p_end > now + skew:
                errors.append("$.interaction: timestamps must not be in the future")
            if p_end < now - timedelta(days=limits["maxAgeDays"]):
                errors.append("$.interaction.endedAt: must be within the last %s days" % limits["maxAgeDays"])

    issues = body.get("issues")
    if isinstance(issues, list):
        if len(issues) > limits["issuesMaxItems"]:
            errors.append("$.issues: must have at most %s entries" % limits["issuesMaxItems"])
        severities = props["issues"]["items"]["properties"]["severity"]["enum"]
        for i, issue in enumerate(issues):
            path = "$.issues[%d]" % i
            if not isinstance(issue, dict):
                errors.append("%s: must be an object" % path)
                continue
            if issue.get("severity") not in severities:
                errors.append("%s.severity: must be one of %s" % (path, ", ".join(severities)))
            stage, code = issue.get("stage"), issue.get("code")
            if stage not in stage_codes:
                errors.append("%s.stage: must be a known stage" % path)
            elif code != "other" and code not in stage_codes[stage]:
                errors.append("%s.code: is not valid for its stage" % path)
            desc = issue.get("description")
            if code == "other" and not desc:
                errors.append("%s.description: is required when code is other" % path)
            if isinstance(desc, str) and len(desc) > limits["descriptionMaxLength"]:
                errors.append("%s.description: must be at most %s characters" % (path, limits["descriptionMaxLength"]))
    return errors


def cmd_usage(args):
    status, text, headers = call("GET", base_url(args) + API_PATH)
    return show(status, text, headers, args.raw)


def build_body(args):
    body = {
        "schemaVersion": "1.0",
        "reportId": args.report_id or str(uuid.uuid4()),
        "reporterRole": args.role,
        "interaction": {"startedAt": args.started or now_z(-5), "endedAt": args.ended or now_z()},
        "outcome": args.outcome,
        "issues": [],
    }
    interaction = body["interaction"]
    for field, value in (("fhirVersion", args.fhir_version), ("operation", args.operation),
                         ("resourceType", args.resource_type), ("httpMethod", args.http_method)):
        if value is not None:
            interaction[field] = value
    if args.status is not None:
        interaction["httpStatus"] = args.status
    for field, value in (("counterpartyReference", args.counterparty),
                         ("counterpartyFpi", args.counterparty_fpi),
                         ("endpointReference", args.endpoint)):
        if value is not None:
            body[field] = value
    add_directory_fields(body, args)
    if args.rating is not None:
        body["rating"] = args.rating
    for spec in args.issue or []:
        parts = spec.split(":", 3)
        if len(parts) < 3:
            sys.exit("--issue must be stage:code:severity[:description], got %r" % spec)
        issue = {"stage": parts[0], "code": parts[1], "severity": parts[2]}
        if len(parts) == 4 and parts[3]:
            issue["description"] = parts[3]
        body["issues"].append(issue)
    return body


def cmd_submit(args):
    key = require_key(args)
    if args.file:
        try:
            raw = open(args.file, "rb").read()
        except OSError as exc:
            sys.exit("cannot read %s: %s" % (args.file, exc))
        try:
            body = json.loads(raw)
        except ValueError as exc:
            sys.exit("%s: invalid JSON (%s)" % (args.file, exc))
        payload = raw
    else:
        body = build_body(args)
        payload = body

    if not args.no_validate:
        errs = validate(body)
        if errs:
            print("Local validation failed (use --no-validate to send anyway, e.g. to see the server's 400):",
                  file=sys.stderr)
            for err in errs:
                print("  - %s" % err, file=sys.stderr)
            return 1

    status, text, headers = call("POST", base_url(args) + API_PATH, key=key, body=payload)
    rc = show(status, text, headers, args.raw)
    if isinstance(body, dict) and body.get("reportId"):
        print("# reportId=%s" % body["reportId"], file=sys.stderr)
    return rc


def cmd_receipt(args):
    key = require_key(args)
    status, text, headers = call("GET", base_url(args) + API_PATH + "/" + args.report_id, key=key)
    return show(status, text, headers, args.raw)


def cmd_example(args):
    names = sorted(EXAMPLES)
    if not args.name:
        print("available examples (example <name>):")
        for name in names:
            print("  %s" % name)
        return 0
    want = args.name[:-5] if args.name.endswith(".json") else args.name
    match = [n for n in names if n == want] or [n for n in names if want in n]
    if not match:
        sys.exit("no example matching %r. Run `example` with no name to list them." % args.name)
    print(json.dumps(EXAMPLES[match[0]], indent=2))
    return 0


def cmd_validate(args):
    try:
        body = json.loads(open(args.file, "rb").read())
    except OSError as exc:
        sys.exit("cannot read %s: %s" % (args.file, exc))
    except ValueError as exc:
        print("%s: invalid JSON (%s)" % (args.file, exc), file=sys.stderr)
        return 1
    errs = validate(body)
    if errs:
        print("INVALID: %s" % args.file, file=sys.stderr)
        for err in errs:
            print("  - %s" % err, file=sys.stderr)
        return 1
    print("valid: %s" % args.file)
    return 0


def build_parser():
    parser = argparse.ArgumentParser(prog="npd_feedback.py",
                                     description="Client for the NPD Endpoint Feedback API.")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--base", help="API base URL (env %s, default %s)" % (BASE_ENV, DEFAULT_BASE))
    common.add_argument("--key", help="reporter API key (env %s)" % KEY_ENV)
    common.add_argument("--key-file", help="read the key from a file (default %s if present)" % DEFAULT_KEY_FILE)
    common.add_argument("--raw", action="store_true", help="print the response body unformatted")

    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("usage", parents=[common],
                   help="GET the self-documenting usage doc (no key)").set_defaults(func=cmd_usage)

    sp = sub.add_parser("submit", parents=[common],
                        help="POST a report (a fresh success by default, from --file, or built from flags)")
    sp.add_argument("--file", help="send this JSON file verbatim (skips the flag builder)")
    sp.add_argument("--role", choices=["requester", "responder"], default="requester")
    sp.add_argument("--outcome", choices=["success", "partial-success", "failure", "unknown"], default="success")
    sp.add_argument("--status", type=int, help="interaction.httpStatus")
    sp.add_argument("--rating", type=int, help="1-5")
    sp.add_argument("--report-id", help="UUID v4 (default: generated)")
    sp.add_argument("--started", help="interaction.startedAt (RFC 3339; default: 5s ago)")
    sp.add_argument("--ended", help="interaction.endedAt (RFC 3339; default: now)")
    sp.add_argument("--counterparty", help="counterpartyReference, e.g. Organization/<id>")
    sp.add_argument("--counterparty-fpi", help="counterpartyFpi (bare UUID, payer FPI)")
    sp.add_argument("--endpoint", help="endpointReference, e.g. Endpoint/<id>")
    add_directory_arguments(sp)
    sp.add_argument("--fhir-version")
    sp.add_argument("--operation")
    sp.add_argument("--resource-type")
    sp.add_argument("--http-method")
    sp.add_argument("--issue", action="append", metavar="stage:code:severity[:description]",
                    help="add an issue (repeatable)")
    sp.add_argument("--no-validate", action="store_true", help="skip local validation and send as-is")
    sp.set_defaults(func=cmd_submit)

    rp = sub.add_parser("receipt", parents=[common], help="GET a receipt by reportId")
    rp.add_argument("report_id")
    rp.set_defaults(func=cmd_receipt)

    ep = sub.add_parser("example", parents=[common], help="print a bundled example payload (or list them)")
    ep.add_argument("name", nargs="?")
    ep.set_defaults(func=cmd_example)

    vp = sub.add_parser("validate", parents=[common], help="validate a JSON file locally (no network, no key)")
    vp.add_argument("file")
    vp.set_defaults(func=cmd_validate)

    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    sys.exit(args.func(args))


if __name__ == "__main__":
    main()
