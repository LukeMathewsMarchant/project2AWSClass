# Paradise Plant Company: Serverless Houseplant Catalog

A web page that shows one plant shop's selection at a time. Everything runs on AWS serverless services:

```
Browser -> CloudFront -> S3 (index.html, config.js, plant images)
Browser -> API Gateway (HTTP API) -> Lambda (Python 3.12) -> DynamoDB (Query by store)
```

Try `?store=provo`, `?store=kyoto`, `?store=portland`.

## What is in this folder

| Path | What it is |
|---|---|
| `template.yaml` | Infrastructure as Code (AWS SAM): S3, CloudFront, DynamoDB, Lambda, API Gateway, alarms |
| `backend/app.py` | Lambda function (Python). Query-only access to DynamoDB |
| `backend/test_app.py` | Unit tests (run against a mocked DynamoDB) |
| `frontend/` | `index.html` plus 14 generated plant illustrations |
| `data/plants.json` | The 3 stores, 14 plants and each store's prices (source of truth for the database) |
| `scripts/deploy.sh` | One-command deploy (infrastructure, website, data, cache refresh) |
| `scripts/seed.py` | Loads `data/plants.json` into DynamoDB |
| `scripts/local_dev.py` | Runs the whole site on your laptop with no AWS account |
| `scripts/cost_model.py` | Reproduces the yearly price estimate for 31,000 stores |
| `.github/workflows/deploy.yml` | CI/CD pipeline (GitHub Actions) |
| `docs/architecture.png` | As-built diagram |

---

## Step 0: Install the tools (one time)

1. **AWS account** and credentials on your computer. Easiest: in the AWS console create an IAM user (or use IAM Identity Center) with `AdministratorAccess` for this class project, then run `aws configure`.
2. **AWS CLI v2**: https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html
3. **AWS SAM CLI**: https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html
4. **Python 3.9+** and `pip install boto3`
5. **Windows users:** run the commands in **Git Bash** or **WSL** (the deploy script is a bash script). AWS CloudShell also works (upload the zip, then `pip install aws-sam-cli` if `sam --version` fails).

Check you are logged in to the account you expect:

```bash
aws sts get-caller-identity
```

## Step 1 (optional but recommended): test locally with no AWS

```bash
pip install -r requirements-dev.txt
python -m pytest backend/test_app.py -q      # 4 tests should pass
python scripts/local_dev.py                  # then open http://localhost:8000/?store=kyoto
```

## Step 2: deploy everything

From this folder:

```bash
chmod +x scripts/deploy.sh
./scripts/deploy.sh
```

It will:

1. `sam build` + `sam deploy` the stack named `plant-shop` (S3, CloudFront, DynamoDB, Lambda, API Gateway, alarms). The first deploy takes **5 to 15 minutes**, mostly CloudFront.
2. Write `frontend/config.js` with your real API URL.
3. Upload the site and images to S3.
4. Load the stores and plants into DynamoDB (image URLs point at your CloudFront site).
5. Invalidate the CloudFront cache.

At the end it prints your live URL, such as `https://d1234abcd.cloudfront.net/?store=provo`. **Put that URL at the top of your submission document.**

Use a different region or stack name if you like: `STACK=my-plants AWS_REGION=us-west-2 ./scripts/deploy.sh`

> If you change plants or prices in `data/plants.json`, just run `./scripts/deploy.sh` again.

## Step 3: verify (and grab screenshots for your submission)

```bash
API=<the ApiUrl printed by deploy>
curl "$API/stores"
curl "$API/items?store=kyoto"
```

Screenshots worth taking:

- The live page for two different stores (shows the data changes per store).
- **DynamoDB console -> Tables -> your table -> Explore table items -> Query**: partition key `STORE#kyoto`. This is your proof of "Query, not Scan" and shows the key design.
- **Lambda console -> your function -> Configuration -> Permissions**: the policy shows only `dynamodb:Query`.
- **API Gateway console**: the two routes.
- **CloudFormation console -> plant-shop -> Resources** (proves IaC).
- **S3 console**: the bucket's objects (HTML + images).
- **AWS Pricing Calculator** estimate (see Step 6).

## Step 4 (optional, +3 pts): CI/CD pipeline with GitHub Actions

1. Create a GitHub repository and push this folder to the `main` branch.
2. In AWS **IAM -> Identity providers -> Add provider**: type *OpenID Connect*, provider URL `https://token.actions.githubusercontent.com`, audience `sts.amazonaws.com`.
3. **IAM -> Roles -> Create role -> Web identity**: choose that provider and audience, then use this trust policy (replace the account ID, your GitHub user/org and the repo name):

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": { "Federated": "arn:aws:iam::<ACCOUNT_ID>:oidc-provider/token.actions.githubusercontent.com" },
    "Action": "sts:AssumeRoleWithWebIdentity",
    "Condition": {
      "StringEquals": { "token.actions.githubusercontent.com:aud": "sts.amazonaws.com" },
      "StringLike":   { "token.actions.githubusercontent.com:sub": "repo:<GITHUB_USER>/<REPO>:ref:refs/heads/main" }
    }
  }]
}
```

   Attach `AdministratorAccess` for the class project (broader than ideal; in a real company you would scope it to CloudFormation, S3, Lambda, API Gateway, DynamoDB, CloudFront and IAM role creation).
4. In the GitHub repo: **Settings -> Secrets and variables -> Actions -> New repository secret**, name `AWS_DEPLOY_ROLE_ARN`, value = the role's ARN.
5. Push a small change (or **Actions -> deploy -> Run workflow**). It lints the template, runs the unit tests, and deploys. Take a screenshot of the green run and link it in your submission.

## Step 5 (optional, +1 pt): real domain name

1. **Route 53 -> Registered domains -> Register** a domain (pick an inexpensive extension and check the price first; registration is **not refundable**).
2. **Certificate Manager (ACM)**: switch the console to **N. Virginia (us-east-1)** (required for CloudFront), request a public certificate for `plants.yourdomain.com`, choose DNS validation, and click **Create records in Route 53**. Wait until the status is *Issued*.
3. Redeploy with the domain:

```bash
PARAMS="DomainName=plants.yourdomain.com CertificateArn=arn:aws:acm:us-east-1:123456789012:certificate/xxxx HostedZoneId=ZXXXXXXXXXXXX" ./scripts/deploy.sh
```

The template creates the DNS alias record, and the script re-seeds DynamoDB so image URLs use your domain.

## Step 6: yearly price estimate for 31,000 stores

`python scripts/cost_model.py` prints the full estimate with every assumption (about **$7,809 per year**, roughly $0.25 per store). The submission document already contains this table.

The rubric says to use the **AWS Pricing Calculator** (https://calculator.aws). Re-enter the same line items for one Region and multiply by 3 Regions (or enter all of them), save the estimate, click **Share**, and paste the link in your submission. Make sure CloudFront, WAF, API Gateway, Lambda, DynamoDB (including global tables), S3, Route 53 and CloudWatch all appear, because your production-changes list must be reflected in the estimate.

## Step 7: finish the submission document

Open `Serverless_Project_Submission.docx` and replace every **yellow highlighted** placeholder:

- Live URL, your name(s), repo URL, Pricing Calculator link.
- **AI use and debugging**: add any follow-up prompts you used, then write about something that *actually* broke for you (symptom, cause, fix). Keep it truthful to your own deployment.
- Delete the optional-feature rows you did not complete (pipeline, real URL).

## Keep it running, then clean up

The site must stay live until grades are posted. Idle cost is close to zero (S3, DynamoDB on-demand, Lambda, and low-traffic CloudFront are pay-per-use, with free tiers). **Do not delete the stack until grades are posted.** Afterwards:

```bash
aws s3 rm s3://<BucketName> --recursive
sam delete --stack-name plant-shop
```

If you never get the live site working, the assignment allows a 60-second screen recording instead.

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| Page says "We couldn't load the plants" and the console shows a **CORS** error | Make sure `frontend/config.js` contains your real API URL (not `REPLACE_WITH_API_URL`), then rerun `./scripts/deploy.sh`. CORS is configured both on the HTTP API and in the Lambda response. |
| `AccessDeniedException` in the Lambda CloudWatch logs | The function role needs `dynamodb:Query` on the table (already in `template.yaml`). Redeploy if you edited the template. |
| Data looks like `{"S": "Glazed"}` | You are using the low-level client. This project uses the boto3 *resource* API, which returns plain values. |
| Site shows `AccessDenied` XML | CloudFront is still deploying or the bucket policy has not propagated. Wait a few minutes. Always open the CloudFront URL, not the raw S3 URL (the bucket is private on purpose). |
| Broken images | Re-run the seed with the right base URL: `python scripts/seed.py --table <TableName> --base-url https://<your-site>` |
| Stack stuck in `ROLLBACK_COMPLETE` | `sam delete --stack-name plant-shop`, fix the error shown in CloudFormation **Events**, deploy again. |
| `sam: command not found` | Install the SAM CLI (Step 0) and reopen your terminal. |
| Old version still showing | CloudFront cache: `aws cloudfront create-invalidation --distribution-id <DistributionId> --paths "/*"` (the deploy script already does this). |

---

## Rubric checklist (140 points)

| Rubric item | Where it is satisfied |
|---|---|
| S3 hosts web assets (14) | Private bucket with `index.html`, `config.js`, 14 images; image URLs stored in DynamoDB |
| Lambda (25) | `backend/app.py`, Python 3.12 |
| API Gateway (25) | HTTP API with `GET /stores` and `GET /items?store=` |
| DynamoDB queried by store (28) | `pk = STORE#<id>`, `sk = ITEM#<plant>`; `Key("pk").eq(...)` Query, no Scan; 3 stores x 7 plants; each plant has name, image URL, price, rating, light, care |
| As-built diagram (7) | `docs/architecture.png`, embedded in the submission document |
| Production changes (7) | Section 4 of the submission document (5 items, each one sentence) |
| Price estimate (14) | Section 5 of the submission document + Pricing Calculator link (you add) |
| AI use and debugging (6) | Section 6: your prompts + the real problem you hit (you add) |
| Looks professional (5) | Responsive design, sorting, loading and error states |
| CloudFront (.5) | Included |
| IaC (3) | `template.yaml` (SAM) |
| Pipeline (3) | `.github/workflows/deploy.yml` (you must set it up in Step 4) |
| Non-JavaScript Lambda (3) | Python |
| Real URL (1) | Step 5 (you must register a domain) |
| Other enhancements (1.5) | Least-privilege IAM, validation, throttling, alarms + SNS, PITR, unit tests in CI |
# project2AWSClass
