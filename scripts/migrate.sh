#!/bin/bash

set -euo pipefail

export MSYS_NO_PATHCONV=1

AWS_REGION="eu-north-1"
ASG_NAME="remoteledmatrix-backend"
IMAGE="${1:-<account-id>.dkr.ecr.eu-north-1.amazonaws.com/remoteledmatrix-backend:latest}"

ENV_FILE="/etc/remoteledmatrix/backend.env"
REGISTRY="${IMAGE%%/*}"

INSTANCE_ID=$(aws autoscaling describe-auto-scaling-groups \
    --region "${AWS_REGION}" \
    --auto-scaling-group-names "${ASG_NAME}" \
    --query "AutoScalingGroups[0].Instances[?LifecycleState=='InService'] | [0].InstanceId" \
    --output text)

if [[ -z "${INSTANCE_ID}" || "${INSTANCE_ID}" == "None" ]]; then
    echo "No running instances in ${ASG_NAME}" >&2
    exit 1
fi

echo "Migrating on ${INSTANCE_ID} with ${IMAGE}"

COMMAND_ID=$(aws ssm send-command \
    --region "${AWS_REGION}" \
    --instance-ids "${INSTANCE_ID}" \
    --document-name AWS-RunShellScript \
    --comment "remoteledmatrix migrations" \
    --parameters "{\"commands\": [
        \"set -euo pipefail\",
        \"aws ecr get-login-password --region ${AWS_REGION} | docker login --username AWS --password-stdin ${REGISTRY}\",
        \"docker pull ${IMAGE}\",
        \"docker run --rm --network host --env-file ${ENV_FILE} ${IMAGE} alembic upgrade head\"
    ]}" \
    --query Command.CommandId \
    --output text)

aws ssm wait command-executed --region "${AWS_REGION}" --command-id "${COMMAND_ID}" --instance-id "${INSTANCE_ID}" || true

aws ssm get-command-invocation \
    --region "${AWS_REGION}" \
    --command-id "${COMMAND_ID}" \
    --instance-id "${INSTANCE_ID}" \
    --query "[StandardOutputContent, StandardErrorContent]" \
    --output text

STATUS=$(aws ssm get-command-invocation \
    --region "${AWS_REGION}" \
    --command-id "${COMMAND_ID}" \
    --instance-id "${INSTANCE_ID}" \
    --query Status \
    --output text)

echo "Migration: ${STATUS}"
[[ "${STATUS}" == "Success" ]]
