# Retell Agent Setup Guide

This document explains how to use the generated **Retell Agent Draft Spec** (`agent_spec.json`) with Retell's platform.

---

## 1. Create a Retell Account

1. Go to [https://www.retellai.com](https://www.retellai.com)
2. Click **Sign Up** and create a free account
3. Verify your email and log in to the Retell dashboard

> **Note:** Retell's free tier includes trial credits for testing. You do **not** need a paid plan to evaluate the platform.

---

## 2. Understand the Agent Spec

Each account processed by the pipeline produces an `agent_spec.json` located at:

```
outputs/accounts/<account_id>/v1/agent_spec.json   (after demo)
outputs/accounts/<account_id>/v2/agent_spec.json   (after onboarding)
```

The spec contains:

| Field | Description |
|---|---|
| `agent_name` | Display name for the agent (e.g. "Clara - Ben's Electric Solutions") |
| `system_prompt` | The full conversation script with business-hours + after-hours flows |
| `voice_style` | Voice personality (professional, calm, friendly) |
| `language` | Language code (en-US) |
| `timezone` | IANA timezone for the business |
| `key_variables` | Business hours, emergency contacts, office address |
| `call_transfer_protocol` | Transfer method, timeout, announcement script |
| `fallback_protocol` | What to say if transfer fails |
| `tool_invocation_placeholders` | Internal function names (never spoken to callers) |

---

## 3. API Access (If Available on Free Tier)

If Retell provides API access on the free tier, you can create agents programmatically:

```bash
curl -X POST https://api.retellai.com/v2/create-agent \
  -H "Authorization: Bearer YOUR_RETELL_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "agent_name": "Clara - Ben'\''s Electric Solutions",
    "voice_id": "11labs-Adrian",
    "response_engine": {
      "type": "retell-llm",
      "llm_id": "YOUR_LLM_ID"
    }
  }'
```

To find your API key:
1. Go to the Retell Dashboard → **Settings** → **API Keys**
2. Copy the key and set it as `RETELL_API_KEY` in your `.env`

> **Important:** If the free tier does not allow programmatic agent creation, follow the manual steps below instead. Do not hack or bypass any restrictions.

---

## 4. Manual Import Steps (Recommended for Free Tier)

Since Retell's free tier may not include full API access for agent creation, follow these steps to manually configure the agent using the generated spec:

### Step 1: Create a New Agent
1. Log in to [Retell Dashboard](https://app.retellai.com)
2. Click **Create Agent** (or **+ New Agent**)
3. Enter the `agent_name` from your `agent_spec.json` (e.g. "Clara - Ben's Electric Solutions")

### Step 2: Configure the Voice
1. In the agent settings, select a voice style matching `voice_style`: **professional, calm, friendly**
2. Set language to `en-US`
3. Recommended voice options: "Adrian" or "Rachel" for a professional tone

### Step 3: Paste the System Prompt
1. Navigate to the **LLM / Prompt** section of your agent
2. Open your `agent_spec.json` and copy the entire `system_prompt` field
3. Paste it into Retell's prompt editor
4. This prompt already includes:
   - Business hours greeting and routing flow
   - After-hours greeting and emergency triage flow
   - Call transfer scripts with fallback language
   - Rules against mentioning tools/APIs to callers

### Step 4: Set Key Variables
1. In the agent settings, set these variables (matching `key_variables` in the spec):
   - **Company Name**: from `key_variables.company_name`
   - **Business Hours**: from `key_variables.business_hours_human_readable`
   - **Timezone**: from `key_variables.timezone`
   - **Office Address**: from `key_variables.office_address`

### Step 5: Configure Call Transfer
1. Go to **Call Transfer** settings
2. Set transfer method to **Warm Transfer**
3. Set timeout to the value in `call_transfer_protocol.timeout_seconds` (default: 60s)
4. Add the emergency contact phone numbers from `key_variables.emergency_contacts`

### Step 6: Test the Agent
1. Use Retell's built-in **Test Call** feature
2. Try both scenarios:
   - A non-emergency call during business hours
   - An emergency call after hours
3. Verify the agent follows the flows defined in your system prompt

---

## 5. Upgrading from v1 to v2

When the onboarding pipeline produces a v2 agent spec:

1. Open `outputs/accounts/<account_id>/v2/changelog.json` to review what changed
2. Open the updated `v2/agent_spec.json`
3. In Retell Dashboard, edit the existing agent
4. Replace the system prompt with the v2 version
5. Update any changed variables (hours, contacts, routing rules)
6. The `changelog.json` shows exactly which fields changed and why, making this straightforward

---

## 6. Limitations & Notes

- **No auto-provisioning**: This pipeline generates the agent spec as a JSON file. Importing into Retell is a manual step unless API access is available on the free tier.
- **Tool placeholders**: The `tool_invocation_placeholders` (e.g. `transfer_call`, `log_call_details`) are internal references. They map to Retell's built-in call transfer and logging features — configure those inside Retell's dashboard.
- **Voice selection**: The spec suggests a voice style but doesn't specify a Retell voice ID. Choose a voice in the dashboard that matches the desired tone.
