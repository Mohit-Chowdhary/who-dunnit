# 06 - Security and hosting

The numbers here are starting points. Adjust them after testing.

## Biggest risk: player code

Strangers can send any Python they like, so it must run away from the game server.

### What happens when code runs
1. FastAPI sends the code and test inputs to the sandbox server.
2. The sandbox starts a fresh, locked-down container.
3. A small script calls the function with each input and returns the outputs.
4. The container is deleted.
5. FastAPI compares the outputs with the correct answers.

**Correct answers never enter the sandbox**, so player code can't read them.

### Container limits

| Limit | Value |
|---|---|
| Time | 3 seconds per run |
| Memory | 128 MB |
| CPU | Half a core |
| Processes | 16 |
| Printed output | 10 KB |
| Network | None |
| Files | Read-only, except a small temporary folder |
| User | Not root, with no extra permissions |

The time limit starts once the container is ready, so a slow start doesn't use it up.

In testing, a fork bomb with 64 processes and a full memory became too slow for Docker to kill. So the limit is now 16, and the sandbox lifts the memory and CPU limits for the moment before it removes a container.

Use gVisor with Docker if possible, as it adds another layer between player code and the server.

Never use `exec()` in FastAPI, and never give the FastAPI container access to Docker.

## Limits

| Action | Limit |
|---|---|
| Join | Once every 2 seconds per player |
| Wrong room codes | 10 per minute per IP |
| Active rooms | 10 per IP, because a college may share one IP |
| Total rooms | 50 |
| Run tests | Every 3 seconds, one run at a time per player |
| Code size | 10 KB |
| WebSocket message | 32 KB |
| Nickname | 12 characters |

IP addresses are only kept in memory for these limits, and expire quickly.

## Web safety

- Use HTTPS everywhere.
- Set the cookie as `HttpOnly`, `Secure` and `SameSite=Lax`.
- Only accept requests and WebSockets from our own site.
- Show nicknames and code as plain text, never as HTML.
- Check every action on the server. Hiding a button isn't protection.

## DDoS

App code can't stop a large flood, so put Cloudflare in front. The firewall on server 1 should accept web traffic only from Cloudflare, or attackers can go around it.

## Deployment

```
Players -> Cloudflare -> Server 1: Caddy, frontend, FastAPI
                             |
                             v
                         Server 2: code sandbox only
```

- **Server 1** runs one FastAPI process. Caddy serves the frontend on the same domain.
- **Server 2** only accepts connections from server 1, requires a shared secret, and holds no other secrets.
- Use normal servers with Docker, not serverless, because matches need long-lived connections.
- Send a WebSocket ping every 30 seconds to keep connections open.
- Deploy when no matches are running, because a restart ends them.
- Keep secrets in environment variables, not in the repo.

While developing, everything can run on one computer, with a built-in secret that only works there. On real servers, set `SANDBOX_SECRET` on both and `SANDBOX_URL` on server 1. Don't let strangers play until the sandbox is on its own server.

## Logs

Record errors, room counts, and how long code runs take. Don't record session tokens or player code.
