#!/bin/bash
# Push Docker image to ECR
# Usage: ./ecr-push.sh <aws-account-id> <region>

ACCOUNT_ID=$1
REGION=${2:-eu-west-2}
REPO_NAME="fraud-investigation-agent"
IMAGE_TAG="latest"

echo "Logging into ECR..."
aws ecr get-login-password --region $REGION | \
  docker login --username AWS --password-stdin $ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com

echo "Building image..."
docker build -t $REPO_NAME -f infra/docker/Dockerfile .

echo "Tagging image..."
docker tag $REPO_NAME:$IMAGE_TAG \
  $ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/$REPO_NAME:$IMAGE_TAG

echo "Pushing image..."
docker push $ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/$REPO_NAME:$IMAGE_TAG

echo "Done. Image pushed to ECR."