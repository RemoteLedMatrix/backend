#!/bin/bash

set -euo pipefail

AWS_REGION="eu-north-1"
IMAGE="<account-id>.dkr.ecr.eu-north-1.amazonaws.com/remoteledmatrix-backend:latest"
SECRET_IDS=(
    "remoteledmatrix/backend"
    "remoteledmatrix/api-key"
)
LOG_GROUP="/remoteledmatrix/backend"

APP_SETTINGS=(
    "AWS_REGION=${AWS_REGION}"
    "FS_BUCKET=patterns"
    "BROKER_TYPE=iot"
    "BROKER_URI=https://<endpoint>-ats.iot.eu-north-1.amazonaws.com"
    "KS_URI=rediss://<cache-endpoint>:6379"
    'CORS_ORIGINS=["https://<distribution>.cloudfront.net"]'
)

ENV_FILE="/etc/remoteledmatrix/backend.env"
CONTAINER="remoteledmatrix-backend"

dnf install -y docker jq
systemctl enable --now docker

REGISTRY="${IMAGE%%/*}"
aws ecr get-login-password --region "${AWS_REGION}" | docker login --username AWS --password-stdin "${REGISTRY}"
docker pull "${IMAGE}"

install -d -m 700 "$(dirname "${ENV_FILE}")"
(
    umask 077
    : > "${ENV_FILE}"

    for SECRET_ID in "${SECRET_IDS[@]}"; do
        aws secretsmanager get-secret-value \
            --region "${AWS_REGION}" \
            --secret-id "${SECRET_ID}" \
            --query SecretString \
            --output text \
            | jq -r 'to_entries[] | "\(.key)=\(.value)"' >> "${ENV_FILE}"
    done

    printf '%s\n' "${APP_SETTINGS[@]}" >> "${ENV_FILE}"
)

docker rm -f "${CONTAINER}" 2> /dev/null || true
docker run -d \
    --name "${CONTAINER}" \
    --restart unless-stopped \
    --network host \
    --env-file "${ENV_FILE}" \
    --log-driver awslogs \
    --log-opt awslogs-region="${AWS_REGION}" \
    --log-opt awslogs-group="${LOG_GROUP}" \
    "${IMAGE}"
