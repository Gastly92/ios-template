# Find an iPhone UDID

Open the trusted Worker's HTTPS address in
Safari on the iPhone you want to register.

1. Choose **Find your UDID**.
   Tap **Download profile** and allow
   the download.
2. In Settings, open **Profile Downloaded**.
   The profile is unsigned. Check the name
   **iOS Template: device ID** and the
   destination before tapping **Install**.
   Cancel if either is unexpected.
3. In Safari, tap **Copy UDID**. Paste it
   into [Apple Developer Devices](https://developer.apple.com/account/resources/devices/list)
   when registering the phone.
4. Remove any remaining profile under
   Settings → General → VPN & Device
   Management.

The profile asks only for the UDID. The
Worker reads the reply in memory and puts
the ID in a redirect fragment. Safari
clears it from the address bar. Reloading
the page loses the ID. The Worker writes
nothing to storage or logs. Treat the ID
as private. This is a display tool and
does not verify device ownership.

## Deploy once for all apps

1. In [Workers & Pages](https://dash.cloudflare.com/?to=/:account/workers-and-pages),
   choose **Create application**, then
   import `Gastly92/ios-template` from
   GitHub. Grant access to that repo
   if needed.
2. Set the Worker name to
   `ios-template-tools`, production branch
   to `main` and root to `tools/worker`.
   Use `node --test test.mjs` for build
   and `npx wrangler deploy` for deploy.
   Disable preview branch builds.
3. Deploy. Under Settings → Build →
   Build watch paths, replace the default
   include with `tools/worker/*` for
   production. No GitHub secrets needed.
4. Open the resulting workers.dev address
   on an iPhone. Compare the copied ID
   with a registered device before
   retiring an older lookup service.

Run `node --test test.mjs` here to test
with synthetic data. A real iPhone is
needed to check the Settings handoff.

## Schema builds

Open `/install/one-hundo` in Safari after
the app publishes a compatible build.
The install page links to a manifest
and streams the IPA via this Worker.

To add an app, add its public Gastly92
repo, title and schema bundle ID to
`apps` in `install.js`. The app publishes
a `schema-install` prerelease with two
files, a uniquely named IPA and
`schema.json`. For example,

```json
{
  "bundle": "com.gastly92.onehundo.schema",
  "version": "123",
  "asset": "schema-123-1.ipa"
}
```

Use the exported app's CFBundleVersion
and name its IPA with the GitHub run ID
and attempt. The Worker accepts only
the registered bundle and current asset.
No GitHub token or Apple key belongs in
the Worker. Anyone can download a public
release. Only publish builds intended
for public distribution.
