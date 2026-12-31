"""In-process moto probe for ledger_export (E2-T13). No network, no AWS account."""

from __future__ import annotations

import json
import os
from datetime import datetime
from decimal import Decimal

os.environ.update(
    AWS_ACCESS_KEY_ID="testing",
    AWS_SECRET_ACCESS_KEY="testing",
    AWS_DEFAULT_REGION="us-east-1",
    AWS_CONFIG_FILE="/dev/null",
    AWS_SHARED_CREDENTIALS_FILE="/dev/null",
)

import boto3
import botocore
import moto
from botocore.stub import Stubber
from moto import mock_aws

print("versions", boto3.__version__, botocore.__version__, moto.__version__)


def show(label, call):
    try:
        out = call()
        print(label, "OK", {k: out[k] for k in ("ETag",) if k in out})
        return out
    except Exception as exc:
        resp = getattr(exc, "response", None) or {}
        print(
            label,
            "ERR",
            type(exc).__name__,
            resp.get("Error", {}).get("Code"),
            resp.get("ResponseMetadata", {}).get("HTTPStatusCode"),
        )
        return None


with mock_aws():
    s3 = boto3.client("s3")
    members = s3.meta.service_model.operation_model("PutObject").input_shape.members
    print("PutObject has IfMatch", "IfMatch" in members, "IfNoneMatch", "IfNoneMatch" in members)
    s3.create_bucket(Bucket="probe-bucket")
    b = {"Bucket": "probe-bucket", "Key": "ledger/2026-12.jsonl"}
    show("get missing key", lambda: s3.get_object(**b))
    print("NoSuchKey is modelled", hasattr(s3.exceptions, "NoSuchKey"))
    show("get missing bucket", lambda: s3.get_object(Bucket="no-such-bucket", Key="k"))
    show("head missing key", lambda: s3.head_object(**b))
    show("head missing bucket", lambda: s3.head_object(Bucket="no-such-bucket", Key="k"))
    show("put IfMatch on missing", lambda: s3.put_object(**b, Body=b"x", IfMatch='"abc"'))
    show("put IfNoneMatch new", lambda: s3.put_object(**b, Body=b"a\n", IfNoneMatch="*"))
    show("put IfNoneMatch existing", lambda: s3.put_object(**b, Body=b"b\n", IfNoneMatch="*"))
    first = show("get", lambda: s3.get_object(**b))
    etag = first["ETag"]
    show("put IfMatch current", lambda: s3.put_object(**b, Body=b"c\n", IfMatch=etag))
    show("put IfMatch stale", lambda: s3.put_object(**b, Body=b"d\n", IfMatch=etag))
    print("body after", s3.get_object(**b)["Body"].read())
    show("put empty", lambda: s3.put_object(Bucket="probe-bucket", Key="empty", Body=b""))
    print("empty body", s3.get_object(Bucket="probe-bucket", Key="empty")["Body"].read())
    s3.put_bucket_policy(
        Bucket="probe-bucket",
        Policy=json.dumps(
            {
                "Version": "2012-10-17",
                "Statement": [
                    {
                        "Effect": "Deny",
                        "Principal": "*",
                        "Action": "s3:GetObject",
                        "Resource": "arn:aws:s3:::probe-bucket/*",
                    }
                ],
            }
        ),
    )
    show("get with bucket-policy Deny", lambda: s3.get_object(**b))
    s3.delete_bucket_policy(Bucket="probe-bucket")
    with Stubber(s3) as stub:
        stub.add_client_error("get_object", "AccessDenied", "Access Denied", 403)
        try:
            s3.get_object(**b)
        except s3.exceptions.NoSuchKey:
            print("stubbed AccessDenied caught as NoSuchKey")
        except botocore.exceptions.ClientError as exc:
            print("stubbed AccessDenied ->", type(exc).__name__, exc.response["Error"]["Code"])

# stdlib facts the row validator relies on
for value in ("4E-7", "0.000000", "100", "0.01499968", "0.5000"):
    print("format", value, "->", format(Decimal(value).normalize(), "f"), "| str:", str(Decimal(value)))
for value in ("NaN", " 1 ", "1_000", "１.5", "1e5", "-0"):
    try:
        print("Decimal accepts", repr(value), Decimal(value))
    except Exception as exc:
        print("Decimal refuses", repr(value), type(exc).__name__)
for value in ("2026-12-31", "2026-12-31T10:00:00Z", "20261231T100000+00:00"):
    parsed = datetime.fromisoformat(value)
    print("fromisoformat", value, "->", parsed.isoformat(timespec="microseconds"), parsed.tzinfo)
print("json NaN", json.loads('{"a": NaN}'))
print("json duplicate key", json.loads('{"a": 1, "a": 2}'))
lone = json.loads('{"a": "\\ud800"}')["a"]
try:
    lone.encode()
    print("lone surrogate encodes")
except UnicodeError as exc:
    print("lone surrogate", type(exc).__name__)
for label, text in (("deep", "[" * 100000), ("bigint", "1" * 5000)):
    try:
        json.loads(text)
        print(label, "parsed")
    except Exception as exc:
        print(label, type(exc).__name__)
