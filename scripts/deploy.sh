#!/usr/bin/env bash
# One-command deploy: infrastructure (SAM) -> site files (S3) -> seed data (DynamoDB) -> CloudFront refresh.
#
#   ./scripts/deploy.sh                       # defaults: stack "plant-shop", region us-east-1
#   STACK=my-stack AWS_REGION=us-west-2 ./scripts/deploy.sh
#   PARAMS="DomainName=plants.example.com CertificateArn=arn:aws:acm:us-east-1:... HostedZoneId=Z123" ./scripts/deploy.sh
set -euo pipefail
cd "$(dirname "$0")/.."

STACK="${STACK:-plant-shop}"
REGION="${AWS_REGION:-${AWS_DEFAULT_REGION:-us-east-1}}"
PARAMS="${PARAMS:-}"

echo "==> Building and deploying stack '$STACK' in $REGION"
sam build
sam deploy \
  --stack-name "$STACK" --region "$REGION" \
  --capabilities CAPABILITY_IAM \
  --resolve-s3 \
  --no-confirm-changeset --no-fail-on-empty-changeset \
  ${PARAMS:+--parameter-overrides $PARAMS}

out() { aws cloudformation describe-stacks --stack-name "$STACK" --region "$REGION" \
  --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" --output text; }

API_URL="$(out ApiUrl)"; BUCKET="$(out BucketName)"; TABLE="$(out TableName)"
SITE_URL="$(out SiteUrl)"; DIST_ID="$(out DistributionId)"

echo "==> Writing frontend/config.js (API: $API_URL)"
printf 'window.APP_CONFIG = { apiUrl: "%s" };\n' "$API_URL" > frontend/config.js

echo "==> Uploading website to s3://$BUCKET"
aws s3 sync frontend/images "s3://$BUCKET/images" --delete --region "$REGION" \
  --cache-control "public,max-age=31536000,immutable"
aws s3 sync frontend "s3://$BUCKET" --delete --region "$REGION" --exclude "images/*" \
  --cache-control "no-cache"

echo "==> Seeding DynamoDB table $TABLE"
python3 scripts/seed.py --table "$TABLE" --base-url "$SITE_URL" --region "$REGION"

echo "==> Invalidating CloudFront cache"
aws cloudfront create-invalidation --distribution-id "$DIST_ID" --paths "/*" >/dev/null

echo
echo "Done!  Site:  $SITE_URL/?store=provo"
echo "       API:   $API_URL/items?store=provo"
