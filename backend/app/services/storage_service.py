import os
from pathlib import Path
from functools import lru_cache

import boto3
from dotenv import load_dotenv
from botocore.client import Config
from botocore.exceptions import BotoCoreError, ClientError


# Load backend/.env explicitly
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(dotenv_path=ENV_FILE)


@lru_cache
def get_s3_client():
    return boto3.client(
        "s3",
        endpoint_url=os.getenv(
            "S3_ENDPOINT_URL",
            "http://localhost:9000"
        ),
        aws_access_key_id=os.getenv("S3_ACCESS_KEY"),
        aws_secret_access_key=os.getenv("S3_SECRET_KEY"),
        region_name=os.getenv("S3_REGION", "us-east-1"),
        config=Config(signature_version="s3v4"),
    )


def get_bucket_name():
    return os.getenv(
        "S3_BUCKET_NAME",
        "invoice-documents"
    )


def ensure_bucket_exists():
    client = get_s3_client()
    bucket = get_bucket_name()

    try:
        client.head_bucket(Bucket=bucket)

    except ClientError as error:
        error_code = str(
            error.response.get("Error", {}).get("Code", "")
        )

        if error_code not in ("404", "NoSuchBucket", "NotFound"):
            raise

        client.create_bucket(Bucket=bucket)


def upload_invoice_file(file_object, object_key, content_type):
    client = get_s3_client()
    bucket = get_bucket_name()

    ensure_bucket_exists()

    try:
        client.upload_fileobj(
            file_object,
            bucket,
            object_key,
            ExtraArgs={
                "ContentType": content_type
            },
        )

        return {
            "bucket": bucket,
            "storage_key": object_key,
        }

    except (BotoCoreError, ClientError) as error:
        raise RuntimeError(
            "Unable to store invoice in MinIO."
        ) from error


def download_invoice_file(object_key):
    """
    Download an invoice from MinIO and return its contents as bytes.
    """

    client = get_s3_client()
    bucket = get_bucket_name()

    try:
        response = client.get_object(
            Bucket=bucket,
            Key=object_key
        )

        file_body = response["Body"]

        try:
            return file_body.read()
        finally:
            file_body.close()

    except (BotoCoreError, ClientError) as error:
        raise RuntimeError(
            "Unable to download invoice from MinIO."
        ) from error
