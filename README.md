# AWS Secrets Manager CSV Importer

A Python script for bulk importing secrets into AWS Secrets Manager from a CSV file. Designed to run in AWS CloudShell with no additional dependencies.

## CSV Format

**Required columns:**

- `UserName` - Secret name/path (e.g., `my-app/db-password`)
- `Password` - Secret value (plaintext or JSON string)

**Optional columns:**

- `Description` - Description for the secret in Secrets Manager

Example `secrets.csv`:

```csv
UserName,Password,Description
my-app/db-password,supersecret123,Production database password
my-app/api-key,abc123xyz,Third-party API key
my-app/db-creds,"{""username"":""admin"",""password"":""s3cret""}",DB credentials as JSON
```

## Usage

```bash
python3 import_secrets.py <csv_file> [options]
```

## Options

- `--dry-run` - Preview what would be created/updated without making changes
- `--update` - Overwrite existing secrets (default behavior skips them)
- `--region us-east-1` - Target a specific AWS region (defaults to session region)
- `--kms-key-id <id>` - Encrypt with a custom KMS key ID or alias (defaults to `aws/secretsmanager`)
- `--tags Key=Value ...` - Apply tags to created secrets (space-separated)

## Examples

```bash
# Dry run to preview
python3 import_secrets.py secrets.csv --dry-run

# Basic import
python3 import_secrets.py secrets.csv

# Import and overwrite any existing secrets
python3 import_secrets.py secrets.csv --update

# Target a specific region with a custom KMS key and tags
python3 import_secrets.py secrets.csv \
  --region us-gov-west-1 \
  --kms-key-id alias/my-cmk \
  --tags Environment=prod Team=security
```

## Output

The script logs each action per secret:

```
Importing secrets from: secrets.csv
  [CREATED] my-app/db-password
  [SKIP] my-app/api-key: already exists (use --update to overwrite)
  [UPDATED] my-app/db-creds
  [FAIL] my-app/bad-secret: Access denied

Results: 1 created, 1 updated, 1 skipped, 1 failed
```

## Notes

- Current CloudShell environments will give you a warning about Boto3/Python 3.9 being deprecated soon. You can ignore that as Cloudshell will automatically update down the line and this will go away. 
- Requires `boto3` (pre-installed in CloudShell).
- Uses your active AWS credentials/session. Ensure your IAM identity has `secretsmanager:CreateSecret`, `secretsmanager:PutSecretValue`, and `secretsmanager:UpdateSecret` permissions.
- Tags are only applied on secret creation, not on updates.
- JSON secret values use doubled quotes for CSV escaping: `"{""key"":""value""}"`.
