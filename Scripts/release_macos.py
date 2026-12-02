#!/usr/bin/env python3
"""Developer ID signing and resumable notarization. Never print credentials."""
import argparse
import base64
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import secrets
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
import uuid

ROOT = Path(__file__).resolve().parent.parent
API_NAMES = ('ASC_API_KEY_ID', 'ASC_API_ISSUER_ID', 'ASC_API_PRIVATE_KEY', 'APPLE_TEAM_ID')
SIGN_NAMES = API_NAMES + ('DEVELOPER_ID_CERTIFICATE', 'DEVELOPER_ID_PRIVATE_KEY')


def run(*args, data=None, env=None, timeout=120):
    try:
        result = subprocess.run([str(x) for x in args], input=data, capture_output=True, env=env, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise RuntimeError(f'{Path(str(args[0])).name} timed out') from None
    if result.returncode:
        # Exception messages must not echo command arguments, keys, or passwords.
        raise RuntimeError(f'{Path(str(args[0])).name} failed (exit {result.returncode})')
    return result.stdout


def required(names):
    missing = [name for name in names if not os.environ.get(name)]
    if missing:
        raise ValueError('Missing repository secrets: ' + ', '.join(missing))
    if not re.fullmatch(r'[A-Z0-9]{10}', os.environ['APPLE_TEAM_ID']):
        raise ValueError('Invalid Apple team identifier')
    if not re.fullmatch(r'[A-Za-z0-9]+', os.environ['ASC_API_KEY_ID']):
        raise ValueError('Invalid Apple API key identifier')
    uuid.UUID(os.environ['ASC_API_ISSUER_ID'])


def write_private(path, data):
    path.write_bytes(data)
    path.chmod(0o600)


@contextmanager
def credentials(signing=False):
    required(SIGN_NAMES if signing else API_NAMES)
    with tempfile.TemporaryDirectory(prefix='macdown-credentials-', dir=os.environ.get('RUNNER_TEMP')) as directory:
        work = Path(directory)
        work.chmod(0o700)
        write_private(work / 'api.p8', os.environ['ASC_API_PRIVATE_KEY'].encode())
        if signing:
            value = os.environ['DEVELOPER_ID_CERTIFICATE'].encode()
            if b'BEGIN CERTIFICATE' not in value:
                value = run('openssl', 'x509', '-inform', 'DER', data=base64.b64decode(value, validate=True))
            write_private(work / 'certificate.pem', value)
            write_private(work / 'identity.pem', os.environ['DEVELOPER_ID_PRIVATE_KEY'].encode())
            validate_identity(work)
        yield work


def validate_identity(work):
    cert, key = work / 'certificate.pem', work / 'identity.pem'
    public = run('openssl', 'x509', '-in', cert, '-pubkey', '-noout')
    if public != run('openssl', 'pkey', '-in', key, '-pubout'):
        raise ValueError('Developer ID certificate and private key do not match')
    run('openssl', 'x509', '-in', cert, '-checkend', '86400', '-noout')
    subject = run('openssl', 'x509', '-in', cert, '-noout', '-subject', '-nameopt', 'RFC2253').decode().partition('=')[2].strip()
    if 'Developer ID Application:' not in subject or not re.search(r'(?:^|,)OU=' + re.escape(os.environ['APPLE_TEAM_ID']) + r'(?:,|$)', subject):
        raise ValueError('A Developer ID Application certificate for the configured team is required')
    details = run('openssl', 'x509', '-in', cert, '-noout', '-text').decode()
    if '1.2.840.113635.100.6.1.13' not in details:
        raise ValueError('Certificate lacks the Developer ID Application marker')


def der_integer(data, offset):
    if data[offset] != 2 or data[offset + 1] & 0x80:
        raise ValueError('Unexpected ECDSA signature encoding')
    size = data[offset + 1]
    return int.from_bytes(data[offset + 2:offset + 2 + size], 'big').to_bytes(32, 'big'), offset + size + 2


def token(key):
    def encode(data):
        return base64.urlsafe_b64encode(data).rstrip(b'=')
    now = int(time.time())
    header = {'alg': 'ES256', 'kid': os.environ['ASC_API_KEY_ID'], 'typ': 'JWT'}
    claims = {'iss': os.environ['ASC_API_ISSUER_ID'], 'iat': now, 'exp': now + 300, 'aud': 'appstoreconnect-v1'}
    message = encode(json.dumps(header).encode()) + b'.' + encode(json.dumps(claims).encode())
    signature = run('openssl', 'dgst', '-sha256', '-sign', key, data=message)
    if signature[0] != 0x30 or signature[1] & 0x80:
        raise ValueError('Unexpected ECDSA signature envelope')
    r, offset = der_integer(signature, 2)
    s, end = der_integer(signature, offset)
    if end != len(signature):
        raise ValueError('Unexpected ECDSA signature length')
    return (message + b'.' + encode(r + s)).decode()


def apple(url, key):
    request = urllib.request.Request(url, headers={'Authorization': 'Bearer ' + token(key)})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        raise RuntimeError(f'Apple credential/service request failed: HTTP {error.code}') from None


def preflight():
    with credentials(signing=True) as work:
        apple('https://api.appstoreconnect.apple.com/v1/apps?limit=1', work / 'api.p8')
        inventory = apple('https://api.appstoreconnect.apple.com/v1/certificates?limit=200', work / 'api.p8')
        confirmed = False
        for item in inventory['data']:
            data = item['attributes'].get('certificateContent')
            if not data:
                continue
            subject = run('openssl', 'x509', '-inform', 'DER', '-noout', '-subject', '-nameopt', 'RFC2253', data=base64.b64decode(data)).decode().partition('=')[2].strip()
            if re.search(r'(?:^|,)OU=' + re.escape(os.environ['APPLE_TEAM_ID']) + r'(?:,|$)', subject):
                confirmed = True
                break
        if not confirmed:
            raise ValueError('Apple API certificate inventory does not confirm the configured team')
    print('Apple API authentication, certificate, team, expiry and key-pair checks passed.')


def macho(path):
    with path.open('rb') as stream:
        return stream.read(4) in (b'\xcf\xfa\xed\xfe', b'\xfe\xed\xfa\xcf', b'\xca\xfe\xba\xbe', b'\xbe\xba\xfe\xca', b'\xca\xfe\xba\xbf', b'\xbf\xba\xfe\xca', b'\xfe\xed\xfa\xce', b'\xce\xfa\xed\xfe')


def entitlements(path):
    result = subprocess.run(['codesign', '-d', '--entitlements', ':-', str(path)], capture_output=True, timeout=120)
    for data in (result.stdout, result.stderr):
        start = data.find(b'<?xml')
        if start >= 0:
            return plistlib.loads(data[start:])
        if data.startswith(b'bplist'):
            return plistlib.loads(data)
    return {}


def sign_tree(app, identity, keychain):
    paths = [p for p in app.rglob('*') if not p.is_symlink()]
    files = sorted((p for p in paths if p.is_file() and macho(p)), key=lambda p: len(p.parts), reverse=True)
    bundles = sorted((p for p in paths if p.is_dir() and p.suffix in {'.app', '.xpc', '.framework', '.bundle'}), key=lambda p: len(p.parts), reverse=True)
    with tempfile.TemporaryDirectory(prefix='macdown-entitlements-', dir=os.environ.get('RUNNER_TEMP')) as directory:
        for index, path in enumerate(files + bundles + [app]):
            permissions = entitlements(path)
            permissions.pop('com.apple.security.get-task-allow', None)
            command = ['codesign', '--force', '--sign', identity, '--keychain', keychain, '--options', 'runtime', '--timestamp']
            if permissions:
                target = Path(directory) / (str(index) + '.plist')
                write_private(target, plistlib.dumps(permissions))
                command += ['--entitlements', target]
            run(*command, path)
            if entitlements(path).get('com.apple.security.get-task-allow'):
                raise ValueError('Distribution code must not permit task debugging')
    run('codesign', '--verify', '--deep', '--strict', app)


def check_version(app):
    info = plistlib.loads((app / 'Contents/Info.plist').read_bytes())
    if info['CFBundleShortVersionString'] != (ROOT / 'Tools/version.txt').read_text().strip() or info['CFBundleVersion'] != (ROOT / 'Tools/build-number.txt').read_text().strip():
        raise ValueError('Packaged release version/build does not match source')
    return info


def sign_submit(app, output):
    check_version(app)
    output.mkdir(parents=True, exist_ok=True)
    with credentials(signing=True) as work:
        keychain = work / 'release.keychain-db'
        password = secrets.token_urlsafe(32)
        env = os.environ.copy()
        env['MACDOWN_TEMP_P12_PASSWORD'] = password
        run('openssl', 'pkcs12', '-export', '-inkey', work / 'identity.pem', '-in', work / 'certificate.pem',
            '-out', work / 'identity.p12', '-passout', 'env:MACDOWN_TEMP_P12_PASSWORD',
            '-keypbe', 'PBE-SHA1-3DES', '-certpbe', 'PBE-SHA1-3DES', '-macalg', 'sha1', env=env)
        try:
            run('security', 'create-keychain', '-p', password, keychain)
            run('security', 'set-keychain-settings', '-lut', '21600', keychain)
            run('security', 'unlock-keychain', '-p', password, keychain)
            run('security', 'import', work / 'identity.p12', '-k', keychain, '-P', password, '-T', '/usr/bin/codesign')
            run('security', 'set-key-partition-list', '-S', 'apple-tool:,apple:,codesign:', '-s', '-k', password, keychain)
            # Apple intermediates are public certificates; no system trust is changed.
            for name in ('DeveloperIDCA', 'DeveloperIDG2CA'):
                with urllib.request.urlopen('https://www.apple.com/certificateauthority/' + name + '.cer', timeout=30) as response:
                    (work / (name + '.cer')).write_bytes(response.read())
                run('security', 'import', work / (name + '.cer'), '-k', keychain)
            fingerprint = run('openssl', 'x509', '-in', work / 'certificate.pem', '-noout', '-fingerprint', '-sha1').decode().strip().split('=')[-1].replace(':', '')
            sign_tree(app, fingerprint, keychain)
            archive = output / 'MacDown-signed.zip'
            run('ditto', '-c', '-k', '--keepParent', app, archive)
            response = json.loads(run('xcrun', 'notarytool', 'submit', archive, '--key', work / 'api.p8',
                                      '--key-id', os.environ['ASC_API_KEY_ID'], '--issuer', os.environ['ASC_API_ISSUER_ID'], '--output-format', 'json', timeout=300))
            submission = str(uuid.UUID(response['id']))
            record = {'id': submission, 'source_commit': run('git', '-C', ROOT, 'rev-parse', 'HEAD').decode().strip(),
                      'sha256': hashlib.sha256(archive.read_bytes()).hexdigest()}
            (output / 'submission.json').write_text(json.dumps(record, indent=2) + '\n')
            print('Developer ID signed app submitted. Waiting is handled on Linux.')
        finally:
            subprocess.run(['security', 'delete-keychain', str(keychain)], capture_output=True)


def wait_for_notary(output, timeout=1800):
    record = json.loads((output / 'submission.json').read_text())
    submission = str(uuid.UUID(record['id']))
    deadline = time.monotonic() + timeout
    with credentials() as work:
        while time.monotonic() < deadline:
            data = apple('https://appstoreconnect.apple.com/notary/v2/submissions/' + submission, work / 'api.p8')
            status = data['data']['attributes']['status']
            (output / 'status.json').write_text(json.dumps({'id': submission, 'status': status}) + '\n')
            print('Apple notarization:', status, flush=True)
            if status == 'Accepted':
                return
            if status in ('Invalid', 'Rejected'):
                try:
                    log_info = apple('https://appstoreconnect.apple.com/notary/v2/submissions/' + submission + '/logs', work / 'api.p8')
                    url = log_info['data']['attributes']['developerLogUrl']
                    with urllib.request.urlopen(url, timeout=30) as response:
                        log = json.load(response)
                    # Preserve diagnostics, never the temporary signed download URL.
                    safe = {k: log[k] for k in ('jobId', 'status', 'statusSummary', 'issues') if k in log}
                    (output / 'notary-log.json').write_text(json.dumps(safe, indent=2) + '\n')
                except Exception:
                    print('Apple rejected the submission; its diagnostic log could not be retrieved.')
                raise RuntimeError('Apple rejected the submission; inspect its notary log before retrying')
            time.sleep(30)
    raise TimeoutError('Still pending. Resume this run ID; do not rebuild or submit a duplicate.')


def finalize(output):
    record = json.loads((output / 'submission.json').read_text())
    status = json.loads((output / 'status.json').read_text())
    if status != {'id': record['id'], 'status': 'Accepted'}:
        raise ValueError('Stapling requires acceptance of this exact submission')
    signed = output / 'MacDown-signed.zip'
    if hashlib.sha256(signed.read_bytes()).hexdigest() != record['sha256']:
        raise ValueError('Signed archive changed after submission')
    if record['source_commit'] != run('git', '-C', ROOT, 'rev-parse', 'HEAD').decode().strip():
        raise ValueError('Resume/finalize must use the original source commit')
    with tempfile.TemporaryDirectory(prefix='macdown-staple-') as directory:
        run('ditto', '-x', '-k', signed, directory)
        app = Path(directory) / 'MacDown.app'
        info = check_version(app)
        run('xcrun', 'stapler', 'staple', app)
        run('xcrun', 'stapler', 'validate', app)
        run('codesign', '--verify', '--deep', '--strict', app)
        run('spctl', '--assess', '--type', 'execute', '--verbose=2', app)
        if shutil.which('syspolicy_check'):
            run('syspolicy_check', 'distribution', app)
        # This launch has no signing credentials or injected test library.
        env = {k: os.environ[k] for k in ('PATH', 'HOME', 'TMPDIR', 'LANG') if k in os.environ}
        with (output / 'startup.log').open('wb') as log:
            process = subprocess.Popen([str(app / 'Contents/MacOS/MacDown'), '-ApplePersistenceIgnoreState', 'YES'], env=env, stdout=log, stderr=log)
            try:
                time.sleep(5)
                if process.poll() is not None:
                    raise RuntimeError('The hardened app exited during normal startup')
            finally:
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        process.kill(); process.wait()
        archive = output / ('MacDown-' + info['CFBundleShortVersionString'] + '-macOS.zip')
        run('ditto', '-c', '-k', '--keepParent', app, archive)
    names = [archive, output / 'MacDown-third-party-sources.zip']
    if not names[1].is_file():
        raise ValueError('Required third-party source materials are missing')
    (output / 'SHA256SUMS').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest() + '  ' + p.name + '\n' for p in names))
    print('Stapling, Gatekeeper, hardened startup, and delivery checks passed.')


def csr(directory):
    directory = directory.resolve()
    if directory == ROOT or ROOT in directory.parents:
        raise ValueError('Signing keys must be created outside the repository')
    directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    run('openssl', 'req', '-new', '-newkey', 'rsa:2048', '-nodes', '-subj', '/CN=MacDown release signing',
        '-keyout', directory / 'developer-id-private.pem', '-out', directory / 'MacDown-Developer-ID.csr')
    (directory / 'developer-id-private.pem').chmod(0o600)
    print('Public CSR:', directory / 'MacDown-Developer-ID.csr')
    print('The private key remains protected locally; it has not been uploaded.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=['preflight', 'sign-submit', 'wait', 'finalize', 'csr'])
    parser.add_argument('--app', type=Path, default=ROOT / 'Artifacts/MacDown.app')
    parser.add_argument('--output', type=Path, default=ROOT / 'Artifacts/Notarized')
    args = parser.parse_args()
    os.umask(0o077)
    if args.phase == 'preflight': preflight()
    elif args.phase == 'sign-submit': sign_submit(args.app.resolve(), args.output.resolve())
    elif args.phase == 'wait': wait_for_notary(args.output.resolve())
    elif args.phase == 'finalize': finalize(args.output.resolve())
    else: csr(args.output)


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        raise SystemExit(str(error))
