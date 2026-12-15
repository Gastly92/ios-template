import plistlib
import unittest
from unittest.mock import Mock, patch

import deliver

ID = 'a' * 32
INFO = dict(CFBundleVersion='27',
            CFBundleIdentifier='x.schema')


class Delivery(unittest.TestCase):
    def test_reject_endpoint_injection(self):
        for account, bucket in [
            (ID + '.example/', 'builds'),
            (ID, '../builds'),
            (ID, 'all/buckets'),
            ('', 'builds'),
        ]:
            with self.assertRaises(
                ValueError
            ):
                deliver.endpoint(
                    account, bucket)

    def test_separate_links(self):
        store = Mock()
        ipa = 'https://example/ipa?a=1&b=2'
        store.put.side_effect = [
            ipa, 'private-link', 'unused']
        visible = deliver.upload(
            store, b'ipa', INFO, 'A & B',
            '123-1')
        self.assertEqual(visible,
                         'install-123-1-')
        calls = store.put.call_args_list
        app, plist, file = [
            c.args for c in calls]
        self.assertTrue(
            app[0].endswith('/app.ipa'))
        item, = plistlib.loads(
            plist[1])['items']
        self.assertEqual(
            item['assets'][0]['url'], ipa)
        meta = item['metadata']
        self.assertEqual(
            meta['bundle-version'], '27')
        self.assertEqual(
            meta['bundle-identifier'],
            'x.schema')
        self.assertEqual(
            meta['title'], 'A & B')
        self.assertTrue(
            file[0].startswith(visible))
        self.assertEqual(
            file[1], b'private-link')

    @patch('deliver.http.client.'
           'HTTPSConnection')
    def test_require_private(self, connect):
        response = Mock(status=200)
        conn = connect.return_value
        get = conn.getresponse
        get.return_value = response
        url = 'https://example/key?sig=x'
        with self.assertRaises(ValueError):
            deliver.check(url)
        get.side_effect = [
            Mock(status=403),
            Mock(status=206)
        ]
        deliver.check(url)
        self.assertEqual(
            conn.request.call_args.args[1],
            '/key?sig=x')

    @patch.dict('os.environ', {
        'ACCOUNT': ID, 'BUCKET': 'builds',
        'AWS_ACCESS_KEY_ID': 'key',
        'AWS_SECRET_ACCESS_KEY': 'test',
    })
    @patch('deliver.check')
    def test_failed_download(self, check):
        store = deliver.Store()
        def cli(cmd, *args, **kw):
            if cmd == 'presign':
                key, flag, ttl = args
                self.assertEqual(
                    flag, '--expires-in')
                self.assertEqual(ttl, '900')
                return (store.host + '/' +
                        key[5:] + '?sig=x')
        store.cli = Mock(side_effect=cli)
        check.side_effect = [
            None, ValueError()]
        with self.assertRaises(ValueError):
            deliver.upload(
                store, b'ipa', INFO,
                'Test', '123-2')
        calls = store.cli.call_args_list
        self.assertEqual(
            [c.args[0] for c in calls],
            ['cp', 'presign'] * 2 +
            ['rm', 'rm'])
        self.assertEqual(
            calls[-1].args[1],
            calls[0].args[2])

    def test_probe_cleanup(self):
        store = Mock()
        store.put.side_effect = ValueError()
        with self.assertRaises(ValueError):
            deliver.probe(store)
        store.rollback.assert_called_once()

    @patch('builtins.print')
    def test_safe_failure(self, log):
        failure = deliver.subprocess
        error = failure.CalledProcessError(
            1, ['hidden'],
            stderr=b'AccessDenied hidden')
        deliver.report(error)
        calls = str(log.call_args_list)
        self.assertIn('AccessDenied', calls)
        self.assertNotIn('hidden', calls)

    @patch('deliver.http.client.'
           'HTTPSConnection')
    def test_missing_auth(self, connect):
        get = connect.return_value
        for status in (400, 206):
            get.getresponse.side_effect = [
                Mock(status=400),
                Mock(status=status)]
            url = 'https://example/obj?sig=x'
            if status == 400:
                with self.assertRaises(
                    ValueError
                ):
                    deliver.check(url)
            else:
                deliver.check(url)
