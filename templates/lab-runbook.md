# <LAB_NAME> — Install & Run

Operator guide for someone who has never run a container. Replace every `<placeholder>`;
`scripts/check_lab.py` fails while any remain. Do not put the intended solution or a flag
value in this file.

## 1. Install Docker

- **macOS / Windows:** install Docker Desktop from docker.com, start it, and wait until
  `docker version` shows both Client and Server.
- **Linux:** install Docker Engine (Ubuntu: `sudo apt-get install docker.io`), then
  `sudo systemctl enable --now docker`. Optionally add yourself to the `docker` group and log
  in again to skip `sudo`.
- **Check:** `docker run --rm hello-world`.

## 2. Build the image

```bash
cd <LAB_NAME>
docker build -t <LAB_NAME> .
```

## 3. Mint a flag for this session

Each session gets a fresh flag. Keep it to yourself; players find it by solving the lab.

```bash
export LAB_FLAG="$(python3 -c "import secrets;print('FLAG{'+secrets.token_urlsafe(24)+'}')")"
```

The app refuses to start if the value does not look like `FLAG{` + 24 or more letters,
digits, `_` or `-` + `}`. If you omit `LAB_FLAG`, the app mints a random one you cannot see;
use that only for a quick look.

## 4. Run it

**On a laptop (only you):**

```bash
docker run --rm --name <LAB_NAME> -p 127.0.0.1:<APP_PORT>:<APP_PORT> -e LAB_FLAG="$LAB_FLAG" <LAB_NAME>
```

Open http://localhost:<APP_PORT>, create an account, and start exploring.

**On a cloud VM for a group (internet lab):**

1. Get the owner's approval and decide the session end time.
2. In the VM's security group / firewall, allow inbound TCP <APP_PORT> **only** from the
   attendees' or venue's egress IPs. Never `0.0.0.0/0`: the app is deliberately vulnerable.
3. Run `docker run -d --rm --name <LAB_NAME> -p <APP_PORT>:<APP_PORT> -e LAB_FLAG="$LAB_FLAG" <LAB_NAME>`.
4. Check from an allowed IP that `http://<VM_PUBLIC_IP>:<APP_PORT>/healthz` returns `ok`, and
   from a non-allowed IP that it does not connect.
5. Share `http://<VM_PUBLIC_IP>:<APP_PORT>` with the group only. Everyone self-registers on
   the same shared instance.
6. Record the deployment (`references/11-deployment.md`, gate `ip_allowlist`).

## 5. Stop and reset

- Stop: `docker stop <LAB_NAME>` (or Ctrl-C in the run terminal).
- Reset: run it again. Nothing is persisted, so every start is a clean slate. Restart between
  groups and mint a new flag each time.
- After a cloud session: terminate the VM, not just the container, and confirm the address no
  longer answers.

## 6. Troubleshooting

| Symptom | Fix |
|---|---|
| `port is already allocated` | Map another host port: `-p 127.0.0.1:8080:<APP_PORT>` and open http://localhost:8080 |
| `permission denied` on Linux | Prefix with `sudo`, or join the `docker` group and log in again |
| Connection refused / blank page | Wait a few seconds; check `docker ps` and `docker logs <LAB_NAME>` |
| Container exits at once with a LAB_FLAG message | The flag has the wrong shape; mint one with step 3 |
| Players see "Too many requests" | Auth endpoints are rate limited per IP; a whole class behind one NAT may hit it — wait a minute |
