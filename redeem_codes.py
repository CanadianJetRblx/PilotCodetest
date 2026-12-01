"""Redeem codes from a text file, one per line. Successful calls consume codes.

PowerShell:
  $env:ROPILOT_TOKEN = 'your current bearer token'
  $env:ROPILOT_COOKIE = 'ropilot_session=...; ropilot_logged_in=1' # if needed
  python redeem_codes.py codes.txt
"""

import argparse
import json
import os
import sys
import time
from itertools import cycle
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', help='Text file containing one code per line')
    parser.add_argument('--field', default='code', help='JSON field name (default: code)')
    parser.add_argument('--delay', type=float, default=1, help='Seconds between requests (default: 1)')
    parser.add_argument('--proxies', help='Proxy list file; rotate one proxy per code')
    parser.add_argument('--proxy-attempts', type=int, default=3, help='Proxy attempts per code before direct fallback (default: 3)')
    args = parser.parse_args()
    token = os.environ.get('ROPILOT_TOKEN', '').strip()
    if not token:
        parser.error('Set the ROPILOT_TOKEN environment variable to a current bearer token')
    if args.delay < 0:
        parser.error('--delay must be non-negative')
    if args.proxy_attempts < 1:
        parser.error('--proxy-attempts must be at least 1')
    try:
        with open(args.file, encoding='utf-8-sig') as f:
            codes = [line.strip() for line in f if line.strip() and not line.lstrip().startswith('#')]
    except OSError as exc:
        parser.error(str(exc))
    if not codes:
        parser.error('No codes found in file')

    proxies = []
    requests = None
    if args.proxies:
        try:
            with open(args.proxies, encoding='utf-8-sig') as f:
                proxies = [line.strip() for line in f if line.strip() and not line.lstrip().startswith('#')]
        except OSError as exc:
            parser.error(str(exc))
        if not proxies:
            parser.error('No proxies found in file')
        try:
            import requests
            import socks  # required by requests for SOCKS proxy URLs
        except ImportError:
            parser.error('Proxy support requires: python -m pip install "requests[socks]"')
        proxy_cycle = cycle(proxies)

    headers = {'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json',
               'Origin': 'https://ropilot.ai', 'Accept': 'application/json'}
    cookie = os.environ.get('ROPILOT_COOKIE', '').strip()
    if cookie:
        headers['Cookie'] = cookie
    for index, code in enumerate(codes):
        if index:
            time.sleep(args.delay)
        if proxies:
            response = None
            for attempt in range(min(args.proxy_attempts, len(proxies))):
                proxy = next(proxy_cycle)
                try:
                    response = requests.post('https://ropilot.ai/api/redeem', json={args.field: code},
                                             headers=headers, proxies={'https': proxy}, timeout=20,
                                             allow_redirects=False)
                    break
                except (requests.exceptions.ProxyError, requests.exceptions.ConnectTimeout):
                    print(f'{code}: proxy connection failed ({attempt + 1}); trying another route.', file=sys.stderr)
                except requests.RequestException as exc:
                    print(f'{code}: request failed; redemption status may be unknown: {exc}', file=sys.stderr)
                    return 1
            if response is None:
                print(f'{code}: proxy attempts exhausted; connecting directly.', file=sys.stderr)
                try:
                    with requests.Session() as session:
                        session.trust_env = False
                        response = session.post('https://ropilot.ai/api/redeem', json={args.field: code},
                                                headers=headers, timeout=20, allow_redirects=False)
                except requests.RequestException as exc:
                    print(f'{code}: direct request failed; redemption status may be unknown: {exc}', file=sys.stderr)
                    return 1
            status, body = response.status_code, response.text
            print(f'{code}: HTTP {status} {body}', flush=True)
            if status in (401, 403, 429) or status >= 500:
                print('Stopping because authentication, rate limiting, or the server needs attention.', file=sys.stderr)
                return 1
            continue
        request = Request('https://ropilot.ai/api/redeem',
                          data=json.dumps({args.field: code}).encode(), headers=headers, method='POST')
        try:
            with urlopen(request, timeout=20) as response:
                status, body = response.status, response.read().decode('utf-8', errors='replace')
        except HTTPError as exc:
            status, body = exc.code, exc.read().decode('utf-8', errors='replace')
        except (URLError, TimeoutError, OSError) as exc:
            print(f'{code}: request failed: {exc}', file=sys.stderr)
            return 1
        print(f'{code}: HTTP {status} {body}', flush=True)
        if status in (401, 403, 429) or status >= 500:
            print('Stopping because authentication, rate limiting, or the server needs attention.', file=sys.stderr)
            return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
