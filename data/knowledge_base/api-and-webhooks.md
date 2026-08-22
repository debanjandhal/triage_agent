# API and Webhooks

## API keys
Create API keys under Settings → Developer → API keys. Keys are scoped to a workspace
and inherit the permissions of the member who created them. Treat a key like a password;
it is shown only once at creation. Revoke a key any time from the same screen.

## Rate limits
The REST API allows 120 requests per minute per key on Pro and 600 per minute on
Business. Exceeding the limit returns HTTP 429 with a `Retry-After` header. Batch reads
where possible and honor `Retry-After` with exponential backoff.

## Webhooks
Register outbound webhook endpoints under Settings → Developer → Webhooks. We POST a
signed JSON payload on task.created, task.updated, and task.completed. Verify the
`X-Flowspace-Signature` HMAC header against your signing secret before trusting a payload.

## Retries and delivery
If your endpoint does not return a 2xx within 10 seconds we retry up to five times with
exponential backoff over an hour. Persistent failures disable the webhook and email the
workspace admins.

## Versioning
The API is versioned by date via the `Flowspace-Version` header. We keep a version stable
for at least 12 months after a new one ships and announce deprecations by email.
