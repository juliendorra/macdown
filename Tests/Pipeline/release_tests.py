"""Cheap signing/notary regression checks; no Apple credentials or CI Mac needed."""
import base64
import json
import os
import plistlib
import shutil
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'Scripts'))
import release_macos as release
import distribution_materials as materials


class ReleaseTests(unittest.TestCase):
    def test_missing_credentials_stop_before_apple_or_build_tools(self):
        with patch.dict(os.environ, {}, clear=True), patch.object(release, 'run') as command:
            with self.assertRaisesRegex(ValueError, 'Missing repository secrets'):
                release.preflight()
            command.assert_not_called()

    def test_tool_failure_does_not_disclose_arguments_or_output(self):
        result = subprocess.CompletedProcess(['tool'], 2, b'sensitive output', b'sensitive diagnostic')
        with patch.object(release.subprocess, 'run', return_value=result):
            with self.assertRaises(RuntimeError) as error:
                release.run('tool', 'sensitive argument')
            self.assertNotIn('sensitive', str(error.exception))

    def test_timeout_does_not_disclose_signing_arguments(self):
        with patch.object(release.subprocess, 'run', side_effect=subprocess.TimeoutExpired(['tool', 'sensitive argument'], 1)):
            with self.assertRaises(RuntimeError) as error:
                release.run('tool', 'sensitive argument')
            self.assertNotIn('sensitive', str(error.exception))

    def test_apple_jwt_has_a_real_p256_signature(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            key = root / 'api.p8'
            release.run('openssl', 'genpkey', '-algorithm', 'EC', '-pkeyopt', 'ec_paramgen_curve:prime256v1', '-out', key)
            with patch.dict(os.environ, {'ASC_API_KEY_ID': 'TESTKEY', 'ASC_API_ISSUER_ID': 'test-issuer'}):
                token = release.token(key)
            header, claims, signature = token.split('.')
            raw = base64.urlsafe_b64decode(signature + '==')
            self.assertEqual(len(raw), 64)
            values = []
            for value in (raw[:32], raw[32:]):
                value = value.lstrip(b'\0') or b'\0'
                if value[0] & 0x80: value = b'\0' + value
                values.append(b'\x02' + bytes([len(value)]) + value)
            body = b''.join(values)
            (root / 'signature.der').write_bytes(b'\x30' + bytes([len(body)]) + body)
            (root / 'public.pem').write_bytes(release.run('openssl', 'pkey', '-in', key, '-pubout'))
            release.run('openssl', 'dgst', '-sha256', '-verify', root / 'public.pem', '-signature', root / 'signature.der', data=(header + '.' + claims).encode())
            payload = json.loads(base64.urlsafe_b64decode(claims + '=='))
            self.assertEqual(payload['aud'], 'appstoreconnect-v1')
            self.assertEqual(payload['exp'] - payload['iat'], 300)

    def test_csr_key_is_outside_repo_and_private(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary) / 'identity'
            release.csr(folder)
            self.assertEqual(stat.S_IMODE((folder / 'developer-id-private.pem').stat().st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(folder.stat().st_mode), 0o700)
            release.run('openssl', 'req', '-in', folder / 'MacDown-Developer-ID.csr', '-verify', '-noout')
        with self.assertRaises(ValueError):
            release.csr(release.ROOT / 'Artifacts/identity')

    def test_signed_app_stapling_requires_matching_acceptance(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            (output / 'submission.json').write_text(json.dumps({'id': 'test', 'sha256': 'wrong'}))
            (output / 'status.json').write_text(json.dumps({'id': 'different', 'status': 'Accepted'}))
            with patch.object(release, 'run') as command:
                with self.assertRaisesRegex(ValueError, 'exact submission'):
                    release.finalize(output)
                command.assert_not_called()

    def test_signed_archive_cannot_change_after_submission(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            (output / 'submission.json').write_text(json.dumps({'id': 'test', 'sha256': 'wrong'}))
            (output / 'status.json').write_text(json.dumps({'id': 'test', 'status': 'Accepted'}))
            (output / 'MacDown-signed.zip').write_bytes(b'changed archive')
            with self.assertRaisesRegex(ValueError, 'changed after submission'):
                release.finalize(output)

    def test_nested_code_is_signed_before_bundles_without_deep_signing(self):
        with tempfile.TemporaryDirectory() as directory:
            app = Path(directory) / 'MacDown.app'
            nested = app / 'Contents/Frameworks/Example.framework'
            nested.mkdir(parents=True)
            (nested / 'Example').write_bytes(b'\xcf\xfa\xed\xfe' + b'fixture')
            calls = []
            def command(*args, **kwargs):
                calls.append(args)
                return b''
            with patch.object(release, 'run', side_effect=command), patch.object(release.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, b'', b'')):
                release.sign_tree(app, 'identity', Path(directory) / 'keychain')
            signed = [args for args in calls if '--sign' in args]
            self.assertEqual([args[-1] for args in signed], [nested / 'Example', nested, app])
            self.assertTrue(all('--deep' not in args and '--timestamp' in args and 'runtime' in args for args in signed))

    def test_signing_removes_debug_access_and_keeps_helper_sandbox(self):
        with tempfile.TemporaryDirectory() as directory:
            app = Path(directory) / 'MacDown.app'
            app.mkdir()
            observed = []
            def command(*args, **kwargs):
                if '--entitlements' in args:
                    observed.append(plistlib.loads(Path(args[args.index('--entitlements') + 1]).read_bytes()))
                return b''
            with patch.object(release, 'run', side_effect=command), patch.object(release, 'entitlements', side_effect=[{'com.apple.security.get-task-allow': True, 'com.apple.security.app-sandbox': True}, {'com.apple.security.app-sandbox': True}]):
                release.sign_tree(app, 'identity', Path(directory) / 'keychain')
            self.assertEqual(observed, [{'com.apple.security.app-sandbox': True}])

    def test_new_license_materials_are_complete(self):
        materials.check()
        self.assertGreater((materials.ROOT / 'LICENSE/mpl-2.0.txt').stat().st_size, 10000)

    def test_unverified_stock_assets_cannot_be_published(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ('LICENSE.md', 'CREDITS.md', 'THIRD_PARTY_NOTICES.md', 'ThirdPartySources.json'):
                shutil.copyfile(materials.ROOT / name, root / name)
            shutil.copytree(materials.ROOT / 'LICENSE', root / 'LICENSE')
            bundle = root / 'MacDown/Resources/Extensions/mermaid.min.js'
            bundle.parent.mkdir(parents=True)
            shutil.copyfile(materials.ROOT / 'MacDown/Resources/Extensions/mermaid.min.js', bundle)
            asset = root / 'MacDown/Resources/Themes/Unreviewed.style'
            asset.parent.mkdir(parents=True)
            asset.write_text('fixture')
            with patch.object(materials, 'ROOT', root):
                with self.assertRaisesRegex(ValueError, 'Public release blocked'):
                    materials.check(public=True)


if __name__ == '__main__':
    unittest.main()
