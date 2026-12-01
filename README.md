# PilotCodetest

Test a text file of Ropilot codes, one at a time. A successful request **redeems** the code to your account.

## Setup

1. Install [Python](https://www.python.org/downloads/) and open PowerShell in this folder.
2. Install proxy support: `python -m pip install "requests[socks]"`.
3. Create `codes.txt` in this folder with one code per line. Put your proxy list in `free-proxy-list.txt`, one proxy URL per line (for example `socks5://host:port`).

## Get your token and cookie

1. Sign in at [ropilot.ai](https://ropilot.ai). Open developer tools with **F12**, then select **Network**.
2. Submit a code on the site's redeem page. Select the request named `redeem` (filter the Network list for `redeem`).
3. Under **Headers → Request Headers**, find `authorization`. Copy only the value after `Bearer `.
4. In the same request headers, copy the `cookie` value, including `ropilot_session=...` and `ropilot_logged_in=1` if present.
5. Paste the values into PowerShell as shown below. Use a fresh token if the site reports an authentication error.

Treat both values like passwords: don't share them or commit them to GitHub. The environment variables last only for the current PowerShell window.

## Run

```powershell
cd E:\PilotCodetest
$env:ROPILOT_TOKEN = 'paste token here, without Bearer'
$env:ROPILOT_COOKIE = 'paste cookie header here'
python redeem_codes.py codes.txt --proxies free-proxy-list.txt
```

Each response is printed. The script rotates proxies, trying up to three different entries per code if connections fail; after those fail it connects directly. Adjust this with `--proxy-attempts 5`. Omit `--proxies free-proxy-list.txt` to connect directly from the start. Only use proxies you trust. A direct fallback exposes your IP address to the site.

The script waits one second between codes; change this with `--delay 2`. It stops on authentication errors, rate limiting, server errors, and uncertain request failures. If the response is lost after submission, check your account before retrying because the code may already have been redeemed.

The request is assumed to use the JSON field `code`. If the site expects another field, pass `--field FIELDNAME`. A 400 response can also include an explanation in the printed response body. The endpoint and request format have not been verified against the live service.
