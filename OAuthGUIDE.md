# NetEssX OAuth 2.0 Integration Guide

This guide explains how to integrate third-party applications with NetEssX using the OAuth 2.0 Authorization Code flow.

## Table of Contents

- [Overview](#overview)
- [Quick Start](#quick-start)
- [Step 1: Register Your Application](#step-1-register-your-application)
- [Step 2: Build the Authorization URL](#step-2-build-the-authorization-url)
- [Step 3: Handle the Callback](#step-3-handle-the-callback)
- [Step 4: Exchange the Code for a Token](#step-4-exchange-the-code-for-a-token)
- [Step 5: Call the API](#step-5-call-the-api)
- [Scopes Reference](#scopes-reference)
- [Error Handling](#error-handling)
- [Security Best Practices](#security-best-practices)
- [Code Examples](#code-examples)
- [Testing Your Integration](#testing-your-integration)

---

## Overview

NetEssX implements OAuth 2.0 **Authorization Code** grant type, which is the most secure flow for server-side applications. It involves three parties:

| Party | Description |
|-------|-------------|
| **Resource Owner** | The NetEssX user who authorizes access |
| **Your Application** | The third-party app requesting access |
| **NetEssX Auth Server** | The authorization server that issues tokens |

### Flow Diagram

```
Your App                     NetEssX Auth Server
    |                               |
    |--- GET /oauth/authorize ----->|  (user redirected to consent page)
    |                               |
    |<--- redirect with ?code= -----|  (user authorizes, code sent back)
    |                               |
    |--- POST /oauth/token -------->|  (exchange code + client_secret)
    |                               |
    |<--- { access_token } ---------|  (token issued)
    |                               |
    |--- GET /api/user/me --------->|  (call API with Bearer token)
    |    Authorization: Bearer ...  |
    |                               |
    |<--- { user data } ------------|  (scoped response)
```

---

## Quick Start

The fastest way to understand the flow is to:

1. Register an OAuth App in **Settings → Developer → My Apps**
2. Add `http://localhost:8080/callback` to your app's **Redirect URIs**
3. Visit **Settings → OAuth Test** and enter your Client ID / Secret
4. Follow the test flow step by step

The test page performs the complete integration automatically. You can inspect the requests and responses to understand how it works.

---

## Step 1: Register Your Application

Navigate to **Settings → Developer → My Apps** and click **Create Application**.

### Required Fields

| Field | Description |
|-------|-------------|
| **App Name** | Your application's display name (shown on the consent screen) |
| **Redirect URIs** | One or more callback URLs (one per line) where users will be sent after authorization |
| **Scopes** | Comma-separated list of scopes your app needs (see [Scopes Reference](#scopes-reference)) |

### After Registration

You will receive two credentials **one time only** — save them securely:

- **Client ID** — A public identifier for your app (format: `oauth_<hex>`)
- **Client Secret** — A confidential secret used to verify your app's identity

> ⚠️ **Security**: The Client Secret is stored hashed (SHA-256) on the server and cannot be recovered. If lost, use the **Reset Secret** button on the app edit page to generate a new one.

---

## Step 2: Build the Authorization URL

Redirect the user's browser to the NetEssX authorization endpoint:

```
GET https://{your-netessx-domain}/oauth/authorize
```

### Parameters

| Parameter | Required | Description |
|-----------|----------|-------------|
| `client_id` | ✅ | Your application's Client ID |
| `redirect_uri` | ✅ | Must exactly match one of your registered Redirect URIs |
| `response_type` | ✅ | Must be `code` |
| `scope` | ✅ | Space-separated list of requested scopes |
| `state` | ❌ | An opaque value (e.g., a random string) that will be echoed back. Recommended for CSRF protection on your side |

### Example URL

```
https://oj.example.com/oauth/authorize?client_id=oauth_abc123...&redirect_uri=https://myapp.com/callback&response_type=code&scope=user:profile%20user:email&state=xyz789
```

### What Happens Next

1. If the user is **not logged in** to NetEssX, they will be redirected to the login page first, then back to the authorization page.
2. The user sees a **consent screen** listing your app's name, description, and the scopes it requests.
3. The user can **Authorize** or **Deny**.
4. On authorization, the browser is redirected to your `redirect_uri` with a `code` parameter.

---

## Step 3: Handle the Callback

After the user authorizes, NetEssX redirects to your callback URL:

```
https://myapp.com/callback?code=abc123def456...&state=xyz789
```

### Verify State (if provided)

If you sent a `state` parameter in the authorization request, **verify that it matches** the value you sent. This prevents CSRF attacks against your callback endpoint.

### Important

If the user **denies** authorization:

```
https://myapp.com/callback?error=access_denied&state=xyz789
```

Handle this gracefully by showing the user a message explaining that they denied the request.

---

## Step 4: Exchange the Code for a Token

From your backend server (never from client-side code), make a POST request to exchange the authorization code for an access token:

```
POST https://{your-netessx-domain}/oauth/token
Content-Type: application/x-www-form-urlencoded
```

### Parameters

| Parameter | Required | Description |
|-----------|----------|-------------|
| `grant_type` | ✅ | Must be `authorization_code` |
| `code` | ✅ | The authorization code received in the callback |
| `redirect_uri` | ✅ | Must exactly match the redirect_uri used in Step 2 |
| `client_id` | ✅ | Your application's Client ID |
| `client_secret` | ✅ | Your application's Client Secret |

### Example Request

```bash
curl -X POST https://oj.example.com/oauth/token \
  -d "grant_type=authorization_code" \
  -d "code=abc123def456..." \
  -d "redirect_uri=https://myapp.com/callback" \
  -d "client_id=oauth_abc123..." \
  -d "client_secret=def789ghi012..."
```

### Success Response (HTTP 200)

```json
{
  "access_token": "a1b2c3d4e5f6...",
  "token_type": "Bearer",
  "expires_in": 3600,
  "scope": "user:profile user:email"
}
```

| Field | Description |
|-------|-------------|
| `access_token` | The token to use for API calls |
| `token_type` | Always `Bearer` |
| `expires_in` | Token lifetime in seconds (3600 = 1 hour) |
| `scope` | The scopes that were granted (space-separated) |

### Error Response (HTTP 400/401)

```json
{
  "error": "invalid_grant"
}
```

| Error | Meaning |
|-------|---------|
| `invalid_grant` | Authorization code is invalid, expired, or already used |
| `invalid_client` | Client credentials are incorrect |
| `unsupported_grant_type` | `grant_type` is not `authorization_code` |

> 🔑 **Security**: Authorization codes are **single-use**. If a code is used twice, the second request will return `invalid_grant`. Store the access token server-side; never expose it to the client unless necessary.

---

## Step 5: Call the API

Use the access token to fetch user information:

```
GET https://{your-netessx-domain}/api/user/me
Authorization: Bearer {access_token}
```

### Example Request

```bash
curl -H "Authorization: Bearer a1b2c3d4e5f6..." \
  https://oj.example.com/api/user/me
```

### Example Response

```json
{
  "uid": 42,
  "uname": "example_user",
  "gravatar": "https://..."
}
```

The response varies based on which scopes were granted:

| Scope | Fields in Response |
|-------|-------------------|
| `user:uid` | `uid` (always included) |
| `user:profile` | `uname`, `gravatar` |
| `user:email` | `mail` |

### Unauthorized Response (HTTP 401)

```json
{
  "error": "invalid_token"
}
```

---

## Scopes Reference

| Scope | Description | API Data |
|-------|-------------|----------|
| `user:uid` | View your user ID | `uid` |
| `user:profile` | View your profile (username, avatar) | `uname`, `gravatar` |
| `user:email` | View your email address | `mail` |

---

## Error Handling

### OAuth Flow Errors

| Error | Type | Description |
|-------|------|-------------|
| `invalid_client` | redirect / error | Client ID not found |
| `invalid_redirect_uri` | error page | Redirect URI does not match registered URIs |
| `unsupported_response_type` | redirect | `response_type` is not `code` |
| `invalid_scope` | redirect / error | Requested scope is not recognized |
| `unauthorized_client` | redirect / error | Scope not allowed for this client |
| `access_denied` | redirect | User denied the authorization request |
| `invalid_grant` | API (400) | Code invalid, expired, or already used |
| `invalid_client` | API (401) | Client secret does not match |

### Token / API Errors

All token and API errors return JSON with an `error` field. HTTP status codes:
- **400**: Invalid request (bad grant, unsupported grant type)
- **401**: Authentication failure (invalid client, invalid token, missing token)
- **404**: User not found

---

## Security Best Practices

| Practice | Why |
|----------|-----|
| **Use HTTPS** | All requests must be over HTTPS in production. |
| **Never expose the Client Secret** | Store it server-side only. |
| **Validate the `state` parameter** | Prevents CSRF attacks on your callback endpoint. |
| **Store tokens server-side** | Access tokens grant access to user data. |
| **Use the minimum scopes needed** | Only request the scopes your app genuinely needs. |
| **Handle single-use codes correctly** | Codes expire in 10 minutes and can only be used once. Exchange immediately. |
| **Rotate secrets periodically** | Use the Reset Secret feature to rotate your client secret. |

---

## Code Examples

### Python (aiohttp)

```python
import aiohttp
import secrets

CLIENT_ID = 'oauth_your_client_id'
CLIENT_SECRET = 'your_client_secret'
REDIRECT_URI = 'https://myapp.com/callback'
AUTH_BASE = 'https://oj.example.com'

# Step 2: Build authorization URL
state = secrets.token_urlsafe(32)
auth_url = f'{AUTH_BASE}/oauth/authorize?' + '&'.join([
    f'client_id={CLIENT_ID}',
    f'redirect_uri={REDIRECT_URI}',
    'response_type=code',
    'scope=user:profile',
    f'state={state}',
])
# Redirect user to auth_url...

# Step 3: Handle callback - verify state, extract code

# Step 4: Exchange code for token
async with aiohttp.ClientSession() as session:
    async with session.post(f'{AUTH_BASE}/oauth/token', data={
        'grant_type': 'authorization_code',
        'code': received_code,
        'redirect_uri': REDIRECT_URI,
        'client_id': CLIENT_ID,
        'client_secret': CLIENT_SECRET,
    }) as resp:
        token_data = await resp.json()
        access_token = token_data['access_token']

    # Step 5: Call the API
    async with session.get(f'{AUTH_BASE}/api/user/me', headers={
        'Authorization': f'Bearer {access_token}',
    }) as resp:
        user_data = await resp.json()
        print(user_data['uname'])
```

### Python (requests)

```python
import requests

CLIENT_ID = 'oauth_your_client_id'
CLIENT_SECRET = 'your_client_secret'
REDIRECT_URI = 'https://myapp.com/callback'
AUTH_BASE = 'https://oj.example.com'

# Step 4: Exchange code for token
resp = requests.post(f'{AUTH_BASE}/oauth/token', data={
    'grant_type': 'authorization_code',
    'code': received_code,
    'redirect_uri': REDIRECT_URI,
    'client_id': CLIENT_ID,
    'client_secret': CLIENT_SECRET,
})
token_data = resp.json()
access_token = token_data['access_token']

# Step 5: Call the API
resp = requests.get(f'{AUTH_BASE}/api/user/me', headers={
    'Authorization': f'Bearer {access_token}',
})
user_data = resp.json()
print(user_data)
```

### JavaScript (Node.js with axios)

```javascript
const axios = require('axios');
const crypto = require('crypto');

const CLIENT_ID = 'oauth_your_client_id';
const CLIENT_SECRET = 'your_client_secret';
const REDIRECT_URI = 'https://myapp.com/callback';
const AUTH_BASE = 'https://oj.example.com';

// Step 2: Generate state and redirect
const state = crypto.randomBytes(32).toString('hex');
const authUrl = `${AUTH_BASE}/oauth/authorize?` + new URLSearchParams({
  client_id: CLIENT_ID,
  redirect_uri: REDIRECT_URI,
  response_type: 'code',
  scope: 'user:profile',
  state,
});

// Step 4: Exchange code for token
async function exchangeCode(code) {
  const resp = await axios.post(`${AUTH_BASE}/oauth/token`, null, {
    params: {
      grant_type: 'authorization_code',
      code,
      redirect_uri: REDIRECT_URI,
      client_id: CLIENT_ID,
      client_secret: CLIENT_SECRET,
    },
  });
  return resp.data.access_token;
}

// Step 5: Call the API
async function getUserData(accessToken) {
  const resp = await axios.get(`${AUTH_BASE}/api/user/me`, {
    headers: { Authorization: `Bearer ${accessToken}` },
  });
  return resp.data;
}
```

---

## Testing Your Integration

NetEssX provides a built-in **OAuth Test** page (under **Settings → Developer → OAuth Test**) to simulate the full flow end-to-end:

1. **Register** an OAuth App with the redirect URI shown on the test page
2. **Enter** your Client ID, Secret, and desired scopes
3. **Click "Authorize with NetEssX"** — you'll be redirected to the consent screen
4. **Authorize** the test app — you'll be redirected to the callback results page
5. **Review** the results: token exchange response, API call response, and scope verification table

This test page performs exactly the same flow as a real third-party integration.

---

## Additional Information

| Item | Details |
|------|---------|
| Token Lifetime | 1 hour |
| Authorization Code Lifetime | 10 minutes |
| Token Refresh | Not yet implemented — obtain a new token via re-authorization |
| API Base URL | `https://{your-netessx-domain}` |

---

*For questions or issues, open an issue on the [NetEssX GitHub repository](https://github.com/Gingmzmzx/NetEssX).*
