"""Local-only S3 smoke test. Only touches a unique object in _storage-smoke/."""

import argparse
import os
from urllib.parse import urlsplit
from uuid import UUID, uuid4

import boto3
from botocore import UNSIGNED
from botocore.config import Config
from botocore.exceptions import ClientError

PAYLOAD = b"Car Sharing local object-storage persistence smoke test\n"


def expect_error(operation, codes):
    try:
        operation()
    except ClientError as exc:
        if exc.response["Error"]["Code"] in codes:
            return
        raise
    raise RuntimeError("Expected operation to be rejected")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "mode", choices=["test", "write", "check", "delete"], default="test", nargs="?"
    )
    parser.add_argument("--id", help="UUID from write mode, required for check/delete")
    args = parser.parse_args()
    if args.mode in {"check", "delete"} and not args.id:
        parser.error("check/delete require --id from a previous write")
    test_id = str(UUID(args.id)) if args.id else str(uuid4())
    key = f"_storage-smoke/{test_id}.txt"
    endpoint = os.environ.get("LOCAL_S3_ENDPOINT_URL", "http://localhost:8333")
    url = urlsplit(endpoint)
    if (
        url.scheme != "http"
        or url.hostname not in {"localhost", "127.0.0.1", "seaweedfs"}
        or url.username
        or url.password
        or url.query
        or url.fragment
        or url.path not in {"", "/"}
    ):
        raise ValueError("This test only accepts local SeaweedFS HTTP endpoints, never R2")
    bucket = os.environ.get("LOCAL_S3_BUCKET", "carsharing-local")
    options = {
        "endpoint_url": endpoint,
        "region_name": "us-east-1",
        "aws_access_key_id": os.environ.get("LOCAL_S3_ACCESS_KEY_ID", "carsharing-local"),
        "aws_secret_access_key": os.environ.get(
            "LOCAL_S3_SECRET_ACCESS_KEY", "local-storage-only-change-me"
        ),
        # Explicitly ignore ambient AWS credentials/session tokens and profiles.
        "aws_session_token": "",
    }

    def client(signature_version):
        return boto3.client(
            "s3",
            **options,
            config=Config(
                signature_version=signature_version,
                s3={"addressing_style": "path"},
                connect_timeout=5,
                read_timeout=10,
                retries={"max_attempts": 2},
            ),
        )

    s3 = client("s3v4")
    target = {"Bucket": bucket, "Key": key}

    def check():
        response = s3.get_object(**target)
        with response["Body"] as body:
            if body.read() != PAYLOAD:
                raise RuntimeError("Downloaded object does not match uploaded data")

    def delete():
        s3.delete_object(**target)
        expect_error(lambda: s3.head_object(**target), {"404", "NoSuchKey", "NotFound"})

    s3.head_bucket(Bucket=bucket)
    if args.mode == "write":
        s3.put_object(**target, Body=PAYLOAD, ContentType="text/plain")
        check()
        print(f"Saved persistence probe. ID: {test_id}")
    elif args.mode == "check":
        check()
        print("PASS: saved object survived container recreation")
    elif args.mode == "delete":
        delete()
        print("PASS: removed only the specified smoke-test object")
    else:
        try:
            s3.put_object(**target, Body=PAYLOAD, ContentType="text/plain")
            check()
            anonymous = client(UNSIGNED)
            denied = {"AccessDenied", "InvalidAccessKeyId", "403"}
            expect_error(lambda: anonymous.get_object(**target), denied)
            expect_error(lambda: anonymous.put_object(**target, Body=b"unauthorized"), denied)
            expect_error(lambda: anonymous.delete_object(**target), denied)
            check()
        finally:
            delete()
        print("PASS: authenticated upload/read/delete; anonymous read/write/delete rejected")


if __name__ == "__main__":
    main()
