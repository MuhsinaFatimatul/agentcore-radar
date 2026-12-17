# AgentCore Radar

Automated intelligence feed for AWS Bedrock AgentCore workshop instructors. Collects from 35+ sources, classifies with LLM, emails a digest, and publishes a motivating checklist dashboard on GitHub Pages.

## Architecture

```mermaid
graph LR
    subgraph Sources
        A[AWS Blogs RSS] --> C[Collectors]
        B[GitHub API] --> C
        D[PyPI/npm] --> C
        E[YouTube] --> C
        F[HN/Reddit/dev.to] --> C
        G[Google Alerts RSS] --> C
        H[Competitor feeds] --> C
    end

    subgraph Pipeline
        C --> N[Normalize & Dedupe]
        N --> K[Keyword Filter]
        K --> L[LLM Enrich]
        L --> I[Lab Impact Detect]
        I --> S[Store items.jsonl]
    end

    subgraph Output
        S --> EM[HTML Email]
        S --> DA[Dashboard JSON]
        DA --> GP[GitHub Pages]
    end

    subgraph Trigger
        CR[Cron 06:00 IST] --> WF[GitHub Actions]
        WD[workflow_dispatch] --> WF
        WF --> C
    end
```

## 10-Minute Setup Guide

### Prerequisites

1. A GitHub repo (public for free Pages, or paid plan for private)
2. A Gmail account with 2-Step Verification enabled
3. Node.js 20+ (only if you use the AgentCore CLI locally)
4. Python 3.12+

### Step 1: Gmail App Password

1. Go to https://myaccount.google.com/security
2. Enable **2-Step Verification** if not already on
3. Go to https://myaccount.google.com/apppasswords
4. Create an app password (name it "AgentCore Radar")
5. Copy the 16-character password

### Step 2: YouTube API Key (optional but recommended)

1. Go to https://console.cloud.google.com/apis/credentials
2. Create a project → Enable **YouTube Data API v3**
3. Create an **API Key** (restrict to YouTube Data API)

### Step 3: Google Alerts RSS (for LinkedIn/X content)

Since LinkedIn and X can't be scraped directly:

1. Go to https://www.google.com/alerts
2. Create alerts for:
   - `"Bedrock AgentCore"`
   - `"AgentCore" site:linkedin.com`
   - `"Strands Agents"`
3. For each alert, click **Show options** → set **Deliver to: RSS feed**
4. Copy the RSS feed URL for each alert
5. Store them comma-separated in the `GOOGLE_ALERTS_FEEDS` secret

### Step 4: AWS OIDC Role (only if using Bedrock LLM)

If you want LLM enrichment via Amazon Bedrock:

```bash
# Create the OIDC provider (once per AWS account)
aws iam create-open-id-connect-provider \
  --url https://token.actions.githubusercontent.com \
  --client-id-list sts.amazonaws.com \
  --thumbprint-list 6938fd4d98bab03faadb97b34396831e3780aea1

# Create the IAM role
cat > trust-policy.json << 'EOF'
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"Federated": "arn:aws:iam::YOUR_ACCOUNT_ID:oidc-provider/token.actions.githubusercontent.com"},
    "Action": "sts:AssumeRoleWithWebIdentity",
    "Condition": {
      "StringEquals": {"token.actions.githubusercontent.com:aud": "sts.amazonaws.com"},
      "StringLike": {"token.actions.githubusercontent.com:sub": "repo:YOUR_ORG/agentcore-radar:*"}
    }
  }]
}
EOF

aws iam create-role --role-name AgentCoreRadarRole --assume-role-policy-document file://trust-policy.json

# Attach Bedrock invoke permission
cat > bedrock-policy.json << 'EOF'
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": "bedrock:InvokeModel",
    "Resource": "*"
  }]
}
EOF

aws iam put-role-policy --role-name AgentCoreRadarRole --policy-name BedrockInvoke --policy-document file://bedrock-policy.json
```

### Step 5: Set GitHub Secrets

```bash
# Required
gh secret set GMAIL_USER          # your Gmail address
gh secret set GMAIL_APP_PASSWORD  # the 16-char app password
gh secret set EMAIL_TO            # recipient(s), comma-separated

# Optional
gh secret set YOUTUBE_API_KEY
gh secret set ANTHROPIC_API_KEY
gh secret set REDDIT_CLIENT_ID
gh secret set REDDIT_CLIENT_SECRET
gh secret set GOOGLE_ALERTS_FEEDS  # comma-separated RSS URLs
gh secret set AWS_ROLE_ARN         # arn:aws:iam::...:role/AgentCoreRadarRole
```

### Step 6: Set GitHub Variables

```bash
gh variable set LLM_PROVIDER --body "none"           # none|bedrock|anthropic
gh variable set DASHBOARD_URL --body "https://YOUR_USERNAME.github.io/agentcore-radar/"
gh variable set AWS_REGION --body "us-east-1"         # if using Bedrock
gh variable set MAX_LLM_ITEMS_PER_RUN --body "80"
```

### Step 7: Enable GitHub Pages

1. Go to repo **Settings → Pages**
2. Set **Source** to **GitHub Actions**
3. Note: for private repos, GitHub Pages requires a paid plan

### Step 8: First Run

```bash
gh workflow run radar.yml -f dry_run=false -f lookback_days=30
```

Watch the run:
```bash
gh run watch
```

### Keeping it Active

GitHub disables scheduled workflows in repos with no activity for 60 days. The daily data commit keeps the repo active, but if you notice runs stop:

1. Go to **Actions** tab
2. Click on the disabled workflow
3. Click **Enable workflow**

## Local Development

```bash
# Clone and setup
cp .env.example .env  # fill in your values
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Dry run (writes to out/ and site/, no email)
python -m radar.main --dry-run --lookback-days 14

# Open the email preview
open out/email.html

# Open the dashboard
open site/index.html

# Run tests
python -m pytest tests/ -v
```

## Adding a Source

1. Edit `config/sources.yaml` and add your source
2. If it uses a new collector type, add a module in `radar/collectors/`
3. Register it in `radar/collectors/__init__.py` COLLECTOR_MAP
4. Run `python -m radar.main --dry-run` to test

## Secrets & Variables Reference

| Name | Type | Required | Description |
|------|------|----------|-------------|
| `GMAIL_USER` | Secret | Yes | Gmail address for sending |
| `GMAIL_APP_PASSWORD` | Secret | Yes | Gmail App Password (16 chars) |
| `EMAIL_TO` | Secret | Yes | Recipient email(s), comma-separated |
| `YOUTUBE_API_KEY` | Secret | No | YouTube Data API v3 key |
| `ANTHROPIC_API_KEY` | Secret | No | Anthropic API key (if LLM_PROVIDER=anthropic) |
| `REDDIT_CLIENT_ID` | Secret | No | Reddit OAuth app client ID |
| `REDDIT_CLIENT_SECRET` | Secret | No | Reddit OAuth app client secret |
| `GOOGLE_ALERTS_FEEDS` | Secret | No | Comma-separated Google Alerts RSS URLs |
| `AWS_ROLE_ARN` | Secret | No | IAM role ARN for Bedrock OIDC |
| `LLM_PROVIDER` | Variable | No | `none` (default) / `bedrock` / `anthropic` |
| `BEDROCK_MODEL_ID` | Variable | No | Bedrock model ID |
| `AWS_REGION` | Variable | No | AWS region (default: us-east-1) |
| `DASHBOARD_URL` | Variable | No | Your GitHub Pages URL |
| `MAX_LLM_ITEMS_PER_RUN` | Variable | No | LLM item cap (default: 80) |

## Source Status

Built and verified against live endpoints. See `config/sources.yaml` for the full list.

| Source Type | Count | Notes |
|------------|-------|-------|
| AWS Official (RSS) | 7 | All verified working |
| AWS re:Post | 1 | HTML scrape, fail soft |
| AgentCore Docs | 1 | HTML scrape |
| GitHub Repos | 7 + search | Releases, issues, repo search |
| PyPI | 4 | Version tracking, deprecation detection |
| npm | 1 | @aws/agentcore CLI |
| YouTube | 3 channels + API | RSS + Data API v3 |
| Hacker News | 1 | Algolia API |
| Reddit | 5 subreddits | OAuth required (public .json blocked) |
| dev.to | 3 tags + search | REST API |
| Medium | 3 tag feeds | RSS |
| Stack Overflow | 2 tags + search | REST API |
| Google Alerts | configurable | User-created RSS feeds |
| Alternatives | 4 GitHub + 4 PyPI + 2 RSS | LangGraph, CrewAI, OpenAI, Google ADK, Azure, Vertex |
