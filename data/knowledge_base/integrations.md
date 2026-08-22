# Integrations

## Slack
Connect Slack under Settings → Integrations → Slack and authorize the workspace. Once
connected, you can send task notifications to a channel and create tasks from a Slack
message with the `/flowspace` command. Integrations require the Pro or Business plan.

## GitHub
The GitHub integration links commits and pull requests to tasks. Mention a task ID like
`FS-123` in a commit message or PR title and Flowspace attaches it to that task and
updates its status when the PR merges. Connect it under Settings → Integrations → GitHub.

## Calendar
Sync task due dates to Google Calendar or Outlook as a read-only calendar feed. Copy the
feed URL under Settings → Integrations → Calendar. Changes in Flowspace appear in your
calendar within about an hour.

## Zapier and webhooks
For anything not covered by a native integration, use the Zapier app or outbound
webhooks (see the API documentation). Webhooks fire on task created, updated, and
completed events.

## Disconnecting
Removing an integration under Settings → Integrations revokes its access token
immediately. Historical links created by the integration are kept but stop updating.
