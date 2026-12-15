"""Private R2 handoff for a checked IPA."""
import http.client
import os
from pathlib import Path
import plistlib
import re
import secrets
import subprocess
import sys
from urllib.parse import urlsplit

TTL = 900
ENV = os.environ


def endpoint(account, bucket):
    if not re.fullmatch('[a-f0-9]{32}',
                        account):
        raise ValueError()
    if not re.fullmatch(
        '[a-z0-9][a-z0-9-]{1,61}[a-z0-9]',
        bucket
    ):
        raise ValueError()
    return (f'https://{account}.r2.'
            'cloudflarestorage.com')


def manifest(info, name, url):
    meta = {
        'kind': 'software',
        'title': name,
        'bundle-identifier':
            info['CFBundleIdentifier'],
        'bundle-version':
            info['CFBundleVersion'],
    }
    asset = dict(kind='software-package',
                 url=url)
    item = dict(assets=[asset],
                metadata=meta)
    return plistlib.dumps(dict(items=[item]))


def check(url):
    # Check actual reads, including the
    # unsigned case. Never follow redirects.
    parts = urlsplit(url)
    for query, expected in [
        # Missing auth can be Bad Request.
        # Require the same GET to succeed
        # with its signature below.
        ('', {400, 401, 403, 404}),
        ('?' + parts.query, {200, 206}),
    ]:
        conn = http.client.HTTPSConnection(
            parts.netloc, timeout=20)
        try:
            conn.request(
                'GET', parts.path + query,
                headers={'Range':'bytes=0-0'}
            )
            res = conn.getresponse()
            mode = ('signed' if query
                    else 'anonymous')
            print(f'{mode} GET {res.status}')
            if res.status not in expected:
                raise ValueError()
            if query and not res.read(1):
                raise ValueError()
        finally:
            conn.close()


class Store:
    def __init__(self):
        self.bucket = ENV['BUCKET']
        self.host = endpoint(
            ENV['ACCOUNT'], self.bucket)
        self.keys = []
        self.env = {
            key: ENV[key] for key in (
                'PATH', 'AWS_ACCESS_KEY_ID',
                'AWS_SECRET_ACCESS_KEY')
        }
        if not all(self.env.values()):
            raise ValueError()
        self.env.update(
            AWS_EC2_METADATA_DISABLED='true',
            AWS_CONFIG_FILE=os.devnull,
            AWS_SHARED_CREDENTIALS_FILE=
            os.devnull,
            AWS_REQUEST_CHECKSUM_CALCULATION=
            'when_required',
        )

    def cli(self, *args, body=None):
        # Capture even failures. A diagnostic
        # can contain a signed URL.
        print('R2', args[0])
        return subprocess.run(
            ['aws', '--region', 'auto',
             '--endpoint-url', self.host,
             's3', *args],
            env=self.env, input=body,
            capture_output=True, check=True,
            timeout=180,
        ).stdout.decode().strip()

    def put(self, key, body, mime):
        dest = f's3://{self.bucket}/{key}'
        self.keys.append(dest)
        self.cli('cp', '-', dest,
                 '--no-progress',
                 '--cache-control',
                 'private, no-store',
                 '--content-type', mime,
                 body=body)
        url = self.cli('presign', dest,
                       '--expires-in',
                       str(TTL))
        base = f'{self.host}/{self.bucket}/'
        if not url.startswith(
            base + key + '?'
        ):
            raise ValueError()
        print("Checking access")
        check(url)
        return url

    def rollback(self):
        for dest in reversed(self.keys):
            try:
                self.cli('rm', dest)
            except Exception:
                print('Check R2 cleanup.')


def upload(store, ipa, info, name, run):
    root = secrets.token_hex(16) + '/'
    token = secrets.token_hex(16)
    ticket = f'install-{run}-{token}.txt'
    try:
        link = store.put(
            root + 'app.ipa', ipa,
            'application/octet-stream')
        plist = manifest(info, name, link)
        url = store.put(
            root + 'manifest.plist', plist,
            'application/xml')
        store.put(ticket, url.encode(),
                  'text/plain')
    except Exception:
        store.rollback()
        raise
    return f'install-{run}-'


def probe(store):
    # Test the bucket with harmless data
    # before sending a signed application.
    key = secrets.token_hex(16) + '/test'
    try:
        store.put(key, b'ok', 'text/plain')
    finally:
        store.rollback()


def report(error):
    # Never print exception messages, raw
    # server responses, URLs or CLI output.
    print(type(error).__name__)
    failure = subprocess.CalledProcessError
    if isinstance(error, failure):
        print('CLI exit', error.returncode)
        for code in (
            'AccessDenied',
            'InvalidAccessKeyId',
            'SignatureDoesNotMatch',
            'NoSuchBucket',
            'InvalidArgument',
            'InvalidRequest',
            'NotImplemented',
            'SSL validation failed',
            'RequestTimeTooSkewed',
        ):
            if code.encode() in (
                error.stderr or b''
            ):
                print('R2 error', code)
                break


def main():
    app = Path('build/ipa') / ENV['APP']
    info = plistlib.loads(
        (app / 'Info.plist').read_bytes())
    folder = Path('build/export')
    ipa, = folder.glob('*.ipa')
    run = (ENV['GITHUB_RUN_ID'] + '-' +
           ENV['GITHUB_RUN_ATTEMPT'])
    ticket = upload(
        Store(), ipa.read_bytes(), info,
        ENV['NAME'], run)
    with open(ENV['GITHUB_STEP_SUMMARY'],
              'a') as out:
        print('Download the file starting '
              f'with `{ticket}` from '
              'your private R2 dashboard '
              'and select it on the schema '
              'page in Safari within 15 '
              'minutes.', file=out)


if __name__ == '__main__':
    try:
        if sys.argv[1:] == ['--probe']:
            probe(Store())
        else:
            main()
    except Exception as error:
        report(error)
        sys.exit('Private delivery failed. '
                 'Check R2 settings and '
                 'remove partial uploads.')
