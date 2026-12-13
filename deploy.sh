
#!/bin/bash
set -euo pipefail

cd "$(dirname "$0")"

# Load the project environment variables
set -a
source .env
set +a

echo "Retrieving credentials from AWS Secrets Manager..."

SECRET_JSON=$(aws secretsmanager get-secret-value \
    --secret-id "$AWS_SECRET_NAME" \
    --region "$AWS_REGION" \
    --query SecretString \
    --output text)

# Export sensitive variables for Docker Compose
export MONGO_ROOT_PASSWORD
export MONGO_APP_PASSWORD
export FLASK_SECRET_KEY

MONGO_ROOT_PASSWORD=$(printf '%s' "$SECRET_JSON" | jq -er '.MONGO_ROOT_PASSWORD')
MONGO_APP_PASSWORD=$(printf '%s' "$SECRET_JSON" | jq -er '.MONGO_APP_PASSWORD')
FLASK_SECRET_KEY=$(printf '%s' "$SECRET_JSON" | jq -er '.FLASK_SECRET_KEY')

unset SECRET_JSON

echo "Checking Docker Compose configuration..."

docker compose config -q

echo "Building and starting containers..."

docker compose up -d --build

echo "Application deployed successfully!"
