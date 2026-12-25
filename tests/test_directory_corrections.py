"""Offline checks for both distributions of the feedback client."""

import importlib.util
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
CLIENT = ROOT / "clients/python"
sys.path.insert(0, str(CLIENT / "src"))
from npd_feedback import cli

spec = importlib.util.spec_from_file_location("standalone", CLIENT / "npd_feedback.py")
standalone = importlib.util.module_from_spec(spec)
spec.loader.exec_module(standalone)
CLIENTS = (cli, standalone)
DIRECT = "direct_address_exists_but_not_listed_in_directory"
MISSING = "endpoint_exists_but_entity_not_listed_in_directory"


def report(name):
    path = CLIENT / "src/npd_feedback/examples" / (name + ".json")
    body = json.loads(path.read_text(encoding="utf-8"))
    # The examples illustrate fixed dates. Test directory rules independently of report age.
    body["interaction"] = {"startedAt": cli.now_z(-2), "endedAt": cli.now_z()}
    return body


class DirectoryCorrections(unittest.TestCase):
    def check(self, body, error=None):
        for client in CLIENTS:
            with self.subTest(client=client.__name__):
                errors = client.validate(body)
                if error is None:
                    self.assertEqual(errors, [])
                else:
                    self.assertIn(error, "\n".join(errors))

    def test_catalog_and_clients_agree(self):
        catalog = json.loads((ROOT / "npd_endpoint_connection_issue_vocabulary.json").read_text(encoding="utf-8"))
        codes = {s["stage"]: [p["code"] for p in s["problems"]] for s in catalog["stages"]}
        self.assertEqual(codes, cli._schema()["x-stageCodes"])
        self.assertEqual(cli._schema(), standalone.SCHEMA)

    def test_examples(self):
        for name in ("endpoint-correction", "unlisted-direct-address", "missing-entity", "success"):
            self.check(report(name))

    def test_unlisted_direct_address_can_be_unknown(self):
        body = report("unlisted-direct-address")
        del body["proposedEndpointAddress"]
        self.check(body)
        self.check(dict(body, proposedEndpointAddress="https://example.org"), "bare Direct address")
        body["issues"][0]["stage"] = "directory-discovery"
        self.check(body, "not valid for its stage")

    def test_missing_entity_needs_a_name_and_an_endpoint(self):
        body = report("missing-entity")
        self.check(dict(body, missingEntity={"name": "East Clinic"}))
        for invalid in (None, {}, {"name": "  "}, {"name": 42}, {"name": "East", "unexpected": True}):
            self.check(dict(body, missingEntity=invalid), "$.missingEntity")
        del body["proposedEndpointAddress"]
        self.check(body, "endpointReference")
        self.check(dict(body, endpointReference="Endpoint/east"))
        self.check(dict(body, endpointReference="Organization/east"), "endpointReference")
        del body["missingEntity"]
        self.check(dict(body, endpointReference="Endpoint/east"), "$.missingEntity")

    def test_bad_addresses_and_parent_references(self):
        body = report("missing-entity")
        for value in ("", "relative/path", "https://user@example.org", "https://example.org/?key=x",
                      "https://example.org/#patient", "javascript:alert(1)", 12, None):
            self.check(dict(body, proposedEndpointAddress=value), "$.proposedEndpointAddress")
            self.check(dict(body, missingEntity={"name": "East", "url": value}), "$.missingEntity.url")
        for value in ("", "Parent", "Organization/", "https://example.org", {}):
            self.check(dict(body, missingEntity={"name": "East", "parentReference": value}), "parentReference")

    def test_flags_reach_submission_without_network(self):
        for client in CLIENTS:
            with self.subTest(client=client.__name__):
                args = client.build_parser().parse_args([
                    "submit", "--key", "test-only", "--outcome", "partial-success",
                    "--issue", f"directory-discovery:{MISSING}:warning",
                    "--missing-entity-name", "East Clinic", "--missing-entity-url", "https://example.org/east",
                    "--parent-reference", "Organization/parent",
                    "--proposed-endpoint-address", "intake@direct.example.org",
                ])
                with patch.object(client, "call", return_value=(201, "{}", {})) as post, \
                        patch.object(client, "show", return_value=0), patch("builtins.print"):
                    self.assertEqual(client.cmd_submit(args), 0)
                body = post.call_args.kwargs["body"]
                self.assertEqual(body["missingEntity"], {
                    "name": "East Clinic", "url": "https://example.org/east",
                    "parentReference": "Organization/parent",
                })
                self.assertEqual(body["proposedEndpointAddress"], "intake@direct.example.org")
                self.assertNotIn("counterpartyReference", body)
                self.assertNotIn("endpointReference", body)
                simple = client.build_body(client.build_parser().parse_args([
                    "submit", "--issue", f"direct-protocol:{DIRECT}:warning",
                ]))
                self.assertNotIn("missingEntity", simple)
                self.assertNotIn("proposedEndpointAddress", simple)


class DirectFeedback(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        catalog = json.loads((ROOT / "npd_endpoint_connection_issue_vocabulary.json").read_text(encoding="utf-8"))
        direct = next(s for s in catalog["stages"] if s["stage"] == "direct-protocol")
        cls.problems = direct["problems"]

    def test_every_direct_example_and_perspective(self):
        codes = set()
        for problem in self.problems:
            code = problem["code"]
            with self.subTest(code=code):
                self.assertNotIn(code, codes)
                codes.add(code)
                self.assertIn(problem["messagePerspectives"], (["sender"], ["recipient"], ["sender", "recipient"]))
                issue = problem["example"]
                self.assertEqual((issue["stage"], issue["code"]), ("direct-protocol", code))
                self.assertEqual(issue["severity"], problem["typicalSeverity"])
                body = report("direct-protocol")
                body.update(issues=[issue], outcome=problem["typicalOutcome"])
                for client in CLIENTS:
                    self.assertEqual(client.validate(body), [])
                    wrong = dict(body, issues=[dict(issue, stage="fhir-processing")])
                    self.assertIn("not valid for its stage", " ".join(client.validate(wrong)))

    def test_ai_specific_codes_and_general_accountability(self):
        codes = {p["code"] for p in self.problems}
        self.assertEqual({c for c in codes if c.startswith("AI_ERROR_")}, {
            "AI_ERROR_automated_response_loop", "AI_ERROR_unable_to_reach_human",
            "AI_ERROR_escalation_failed", "AI_ERROR_undisclosed_ai_involvement",
        })
        self.assertTrue({
            "direct_no_accountable_human", "direct_lost_message", "direct_message_improperly_discarded",
            "direct_delivery_unconfirmed", "direct_response_overdue", "direct_expected_response_not_received",
            "direct_suspected_prioritization_failure", "direct_confirmed_prioritization_failure",
            "structured-data-exchange-needed-only-document-provided", "direct_unusable_attachment",
        }.issubset(codes))
        self.assertFalse(any("unmonitored" in code for code in codes))

    def test_direct_examples_in_both_clients(self):
        for path in (CLIENT / "src/npd_feedback/examples").glob("direct-*.json"):
            with self.subTest(example=path.name):
                self.assertEqual(standalone.EXAMPLES[path.stem], json.loads(path.read_text(encoding="utf-8")))
                for client in CLIENTS:
                    self.assertEqual(client.validate(report(path.stem)), [])

    def test_message_direction_is_independent_of_exchange_role(self):
        for client in CLIENTS:
            for role, code in (("requester", "direct_spam_received"), ("responder", "direct_spam_sent"),
                               ("requester", "AI_ERROR_unable_to_reach_human")):
                with self.subTest(client=client.__name__, role=role, code=code):
                    args = client.build_parser().parse_args([
                        "submit", "--role", role, "--issue", f"direct-protocol:{code}:warning",
                    ])
                    body = client.build_body(args)
                    self.assertEqual(body["reporterRole"], role)
                    self.assertEqual(body["issues"], [{"stage": "direct-protocol", "code": code, "severity": "warning"}])
                    self.assertEqual(client.validate(body), [])
