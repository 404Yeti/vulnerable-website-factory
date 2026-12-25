# tideport-sqli — Tideport Logistics shipment tracking lab

Author file. Players receive only the running container's URL; this README, `docs/`, `oracle/`
and `artifacts/` are excluded from the image by `.dockerignore`. Synthetic shipments and
customers only.

One standalone, single-container lab (Node 20, Express, EJS, better-sqlite3 in memory). One
declared vulnerability: SQL injection (CWE-89) in slot `shipment.lookup`, the public
tracking-number query. Easy.

## Build and run on localhost

```bash
docker build -t tideport-sqli .
docker run -d --name tideport -p 127.0.0.1:3300:3000 \
  -e LAB_FLAG="FLAG{$(python3 -c 'import secrets;print(secrets.token_urlsafe(24))')}" tideport-sqli
```

Then open http://localhost:3300. `docker restart tideport` resets the data; `docker rm -f tideport`
removes it. The flag is supplied only at run time (it is not in the image, source or logs).

## Staff sign-in (optional)

The staff account is `ops@tideport.example`. By default it has a random password that is thrown
away, so nobody can sign in. To browse the internal shipments list, add `-e LAB_STAFF_PASSWORD=...`
(12 characters or more) to `docker run`. Staff cannot see embargoed shipments, so this does not
open another route to the flag.

## Layout

| Path | Audience | Purpose |
|---|---|---|
| `src/`, `public/`, `Dockerfile`, `entrypoint` | image | The app; each image keeps only its own slot variant |
| `docs/RUNBOOK.md` | operator | Install, run on a laptop or an IP-allowlisted VM, reset |
| `docs/lab-card.md` | vault | Key details, bootstrap, verification, shortcut review |
| `oracle/oracle.py` | vault | Dual oracle: exploit verified on one build, blocked on the other |
| `artifacts/` | vault | Manifest (hashes only) and redacted evidence |

## Verify (author)

```bash
docker build -t tideport-sqli:vulnerable .
docker build --build-arg LAB_VARIANT=secure -t tideport-sqli:secure .
(umask 077; python3 -c "import secrets;print('LAB_FLAG=FLAG{'+secrets.token_urlsafe(24)+'}');print('LAB_STAFF_PASSWORD='+secrets.token_urlsafe(18))" > run.flag)
docker run -d --rm --name tp-vuln -p 127.0.0.1:3300:3000 --env-file run.flag tideport-sqli:vulnerable
docker run -d --rm --name tp-sec  -p 127.0.0.1:3301:3000 --env-file run.flag tideport-sqli:secure
python3 oracle/oracle.py --base-url http://127.0.0.1:3300 --flag-file run.flag --expect vulnerable
python3 oracle/oracle.py --base-url http://127.0.0.1:3301 --flag-file run.flag --expect blocked
docker stop tp-vuln tp-sec
python3 ../../scripts/check_lab.py .
```

Use fresh containers for each oracle run. `run.flag` is git-ignored; delete it afterwards.
