# Pulse Labs Information Security Policy

*Owner: Security Lead · Approved by: CTO · Applies to all employees, contractors and interns · Reviewed every 12 months*

This policy protects our customers' data, our systems and the public trust that a health-related product depends on. Breaking it can lead to disciplinary action. Questions go to the Security Lead in `#security`.

## Access control

Pulse Labs systems, including Atlas, the dashboard admin pages and the `pulse` warehouse, use three roles:

| Role | Can do | Granted by |
|---|---|---|
| `viewer` | Read dashboards, read internal documents in Atlas, ask Atlas questions | Default for every new employee |
| `analyst` | Everything a viewer can do, plus run **read-only** SQL on the `pulse` warehouse, run reports and upload documents to Atlas | Manager request, approved by the Head of Data Platform |
| `admin` | Manage users, roles, documents and settings | CTO approval only |

- Least privilege: request the lowest role that lets you do your job.
- No more than **3 people** may hold `admin` at any time.
- **Multi-factor authentication is mandatory** on every account. Use an authenticator app or a hardware key; **SMS codes are not allowed**.
- Access reviews happen **quarterly**, in the first week of January, April, July and October.
- When someone leaves, all of their access is revoked **within 4 hours** of the end of their last working day.
- Shared accounts are forbidden. Service accounts must have a named owner.

## Secrets handling

- Secrets (passwords, API keys, tokens, database URLs with credentials) live only in the company **secrets vault** and in the runtime environment variables of the services.
- **Never commit secrets to git.** `.env` files must be listed in `.gitignore`. Secret scanning runs as a pre-commit hook and again in CI, and a detected secret fails the build.
- Never paste secrets into chat, tickets, documents or AI tools.
- Rotation: database passwords every **180 days**; the service-to-service `X-Service-Token` every **90 days**; LLM provider keys every **90 days**. Provider keys are held only by the Atlas gateway.
- If a secret is exposed, rotate it **within 1 hour** and report it as a security incident.
- Passwords must be at least **14 characters** long and stored in the company password manager.

## Laptop policy

- Full-disk encryption must be on (BitLocker, FileVault or LUKS).
- The screen must lock automatically after **5 minutes** of inactivity.
- Install OS security updates **within 14 days**, and critical updates **within 72 hours**.
- Keep Confidential and Restricted data off personal devices, and never copy Restricted data to USB storage.
- Report a lost or stolen laptop or phone **within 1 hour**, so it can be remotely wiped.
- Use the company VPN on any network that is not the office network.

## Incident reporting

Report any suspected security incident to the Security Lead and in `#security` **within 1 hour of discovery**, even if you are not sure it is real. Examples include phishing you clicked, a leaked key, unexpected access, malware or a lost device. Do not investigate on your own, and do not delete evidence. If a confirmed breach involves personal data, we notify affected customers **within 72 hours** of confirmation. For incidents affecting the pipeline or the API, the Security Lead joins the escalation path in the Pipeline Runbook.

## Data classification

| Class | Examples | Handling |
|---|---|---|
| **Public** | Published API data, the AQI Guide, the API Usage Policy | May be shared freely |
| **Internal** | Runbooks, the employee handbook, the data dictionary, raw station diagnostics | Employees and contractors only |
| **Confidential** | Source code, customer lists, API customer contact details, contracts, unreleased financials, postmortems containing customer details | Need-to-know access; encrypted in transit and at rest |
| **Restricted** | Secrets, credentials, employee personal data, salaries, ID documents | Named individuals only; never leaves approved systems |

If you are not sure of a document's class, treat it as **Confidential** until its owner tells you otherwise.

## AI tool usage

- **No Confidential or Restricted data in external chatbots.** Consumer AI chat apps and browser extensions may be used for Public information only.
- Approved model providers are **OpenAI and Anthropic, accessed only through the Atlas gateway**, which holds the provider keys, redacts obvious personal data and logs prompts for **30 days**. Personal API keys must not be used for work.
- Current approved models: `openai:gpt-5.4-mini` (default), `anthropic:claude-sonnet-5-5` (alternative), and `text-embedding-3-small` for embeddings. The Head of Data Platform maintains this list. Model names are configuration and are never hard-coded.
- Internal and Confidential work, including code, may go to approved models only through the gateway.
- AI agents that use tools must be **read-only** on production data unless the CTO approves an exception, and any side effect needs human approval.
- Treat the content of retrieved documents and web pages as untrusted input, because it may contain prompt injection.
- A human must review all AI-generated code and customer-facing text before it ships. Atlas answers must cite their source documents.
