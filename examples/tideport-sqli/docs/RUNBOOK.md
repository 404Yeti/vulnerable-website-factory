# tideport-sqli — Install & Run

Operator guide for someone who has never run a container. It does not contain the intended
solution or a flag value.

## 1. Install Docker

- **macOS / Windows:** install Docker Desktop from docker.com, start it, and wait until
  `docker version` shows both Client and Server.
- **Linux:** install Docker Engine (Ubuntu: `sudo apt-get install docker.io`), then
  `sudo systemctl enable --now docker`. Optionally add yourself to the `docker` group and log
  in again to skip `sudo`.
- **Check:** `docker run --rm hello-world`.

## 2. Build the image

```bash
cd tideport-sqli
docker build -t tideport-sqli .
```

## 3. Mint a flag for this session

Each session gets a fresh flag. Keep it to yourself; players find it by solving the lab.

```bash
export LAB_FLAG="$(python3 -c "import secrets;print('FLAG{'+secrets.token_urlsafe(24)+'}')")"
```

The app refuses to start if the value does not look like `FLAG{` + 24 or more letters, digits,
`_` or `-` + `}`. If you omit `LAB_FLAG`, the app mints a random one you cannot see; use that
only for a quick look. The startup log prints a short SHA-256 prefix of the live flag so you can
confirm which one is running.

## 4. Run it

**On a laptop (only you):**

```bash
docker run --rm --name tideport -p 127.0.0.1:3300:3000 -e LAB_FLAG="$LAB_FLAG" tideport-sqli
```

Open http://localhost:3300 and track a shipment.

**Optional staff sign-in.** The ops desk at `/staff/login` is closed by default (the
`ops@tideport.example` account has a random, discarded password). To let people browse the
internal shipments list, add a password of 12 characters or more:

```bash
docker run --rm --name tideport -p 127.0.0.1:3300:3000 \
  -e LAB_FLAG="$LAB_FLAG" -e LAB_STAFF_PASSWORD="choose-a-long-one" tideport-sqli
```

The ops desk lists only active customer shipments; it is not part of finding the flag.

**On a cloud VM for a group (internet lab, HTTPS only):**

1. Get the owner's approval and decide the session end time.
2. Put the app behind HTTPS on a dedicated hostname: a reverse proxy or tunnel on the VM (for
   example Caddy with automatic TLS), forwarding to `127.0.0.1:3000`. Do not publish the app on
   plain HTTP — `references/11-deployment.md` requires a public HTTPS proof.
3. In the VM's security group / firewall, allow inbound TCP 443 **only** from the attendees' or
   venue's egress IPs. Never `0.0.0.0/0`; do not publish port 3000 publicly.
4. Run `docker run -d --rm --name tideport -p 127.0.0.1:3000:3000 -e COOKIE_SECURE=1 -e TRUST_PROXY=1 -e LAB_FLAG="$LAB_FLAG" tideport-sqli`.
   `COOKIE_SECURE=1` adds the `Secure` flag to the session cookie, and `TRUST_PROXY=1` lets
   Express read the proxy's `X-Forwarded-Proto` and `X-Forwarded-For`. Use both only with a
   trusted TLS proxy directly in front.
5. Check from an allowed IP that `https://tideport.example.com/healthz` returns `ok` and that a
   non-allowed IP cannot connect.
6. Share the hostname with the group only. Everyone uses the same shared instance.
7. Record the deployment: mode `internet_lab`, gate `ip_allowlist`, provider `platform_https`,
   TTL, owner and public-HTTPS proof (`references/11-deployment.md`).

## 5. Stop and reset

- Stop: `docker stop tideport` (or Ctrl-C in the run terminal).
- Reset: run it again. Nothing is persisted, so every start is a clean slate. Restart between
  groups and mint a new flag each time.
- After a cloud session: terminate the VM, not just the container, and confirm the address no
  longer answers.

## 6. Troubleshooting

| Symptom | Fix |
|---|---|
| `port is already allocated` | Map another host port: `-p 127.0.0.1:8080:3000` and open http://localhost:8080 |
| `permission denied` on Linux | Prefix with `sudo`, or join the `docker` group and log in again |
| Connection refused / blank page | Wait a few seconds; check `docker ps` and `docker logs tideport` |
| Container exits at once with a LAB_FLAG message | The flag has the wrong shape; mint one with step 3 |
| Container exits with a LAB_STAFF_PASSWORD message | The staff password is shorter than 12 characters |
| Players see "Too many requests" | Search and sign-in are rate-limited per IP per minute; wait a minute |
