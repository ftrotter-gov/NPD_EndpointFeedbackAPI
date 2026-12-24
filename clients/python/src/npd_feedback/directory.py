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
