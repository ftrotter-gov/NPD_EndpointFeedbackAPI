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
