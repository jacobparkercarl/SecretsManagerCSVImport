#!/usr/bin/env python3
"""
Jacob.Carl
2.24.26
Import secrets into AWS Secrets Manager from a CSV file.

Required CSV format:
  UserName,Password,Description
  my-app/whatever-cred,supersecret123,Production database password
  my-app/api-key,abc123xyz,3rd party API key

For JSON secret values (key/value pairs), use format:
  UserName,Password,Description
  my-app/db-creds,"{""username"":""admin"",""password"":""s3cret""}",DB creds

Usage:
  python3 import_secrets.py secrets.csv [--region us-east-1] [--dry-run] [--update]
"""

import csv
import json
import sys
import argparse
import boto3
from botocore.exceptions import ClientError


def parse_args():
    parser = argparse.ArgumentParser(description="Import secrets from CSV into AWS Secrets Manager")
    parser.add_argument("csv_file", help="Path to CSV file (columns: UserName, Password, Description[optional])")
    parser.add_argument("--region", default=None, help="AWS region (defaults to current session region)")
    parser.add_argument("--dry-run", action="store_true", help="Preview what would be created without making changes")
    parser.add_argument("--update", action="store_true", help="Update existing secrets instead of skipping them")
    parser.add_argument("--kms-key-id", default=None, help="Custom KMS key ID/ARN for encryption")
    parser.add_argument("--tags", nargs="*", help="Tags as Key=Value pairs (e.g., Environment=prod Team=security)")
    return parser.parse_args()


def parse_tags(tag_list):
    tags = []
    if not tag_list:
        return tags
    for t in tag_list:
        if "=" not in t:
            print(f"  [WARN] Skipping malformed tag: {t} (expected Key=Value)")
            continue
        k, v = t.split("=", 1)
        tags.append({"Key": k, "Value": v})
    return tags


def import_secrets(args):
    client = boto3.client("secretsmanager", region_name=args.region)
    tags = parse_tags(args.tags)

    created, updated, skipped, failed = 0, 0, 0, 0

    with open(args.csv_file, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        # Validate CSV headers
        if not reader.fieldnames or "UserName" not in reader.fieldnames or "Password" not in reader.fieldnames:
            print("[ERROR] CSV must have 'UserName' and 'Password' columns. 'Description' column is optional.")
            sys.exit(1)

        has_description = "Description" in reader.fieldnames

        for row_num, row in enumerate(reader, start=2):
            name = row["UserName"].strip()
            value = row["Password"].strip()
            description = row.get("Description", "").strip() if has_description else ""

            if not name:
                print(f"  [SKIP] Row {row_num}: empty UserName")
                skipped += 1
                continue

            if args.dry_run:
                print(f"  [DRY-RUN] Would create/update: {name}")
                continue

            try:
                # Try to create the secret
                create_kwargs = {"Name": name, "SecretString": value}
                if description:
                    create_kwargs["Description"] = description
                if args.kms_key_id:
                    create_kwargs["KmsKeyId"] = args.kms_key_id
                if tags:
                    create_kwargs["Tags"] = tags

                client.create_secret(**create_kwargs)
                print(f"  [CREATED] {name}")
                created += 1

            except ClientError as e:
                if e.response["Error"]["Code"] == "ResourceExistsException":
                    if args.update:
                        try:
                            client.put_secret_value(SecretId=name, SecretString=value)
                            if description:
                                client.update_secret(SecretId=name, Description=description)
                            print(f"  [UPDATED] {name}")
                            updated += 1
                        except ClientError as ue:
                            print(f"  [FAIL] {name}: {ue.response['Error']['Message']}")
                            failed += 1
                    else:
                        print(f"  [SKIP] {name}: already exists (use --update to overwrite)")
                        skipped += 1
                else:
                    print(f"  [FAIL] {name}: {e.response['Error']['Message']}")
                    failed += 1

    print(f"\nResults: {created} created, {updated} updated, {skipped} skipped, {failed} failed")


if __name__ == "__main__":
    args = parse_args()
    print(f"Importing secrets from: {args.csv_file}")
    if args.dry_run:
        print("[DRY-RUN MODE] No changes will be made.\n")
    import_secrets(args)
