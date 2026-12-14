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

## Privacy boundary

This public Worker never serves ad hoc
builds. A signed IPA can contain device
IDs in its provisioning profile. Keep
those files private.

## Schema file picker

Open `/schema` in Safari after following
[private delivery](../../docs/SCHEMA.md).
The page reads a selected install file
locally and makes an iOS install link.
It has no R2 binding, login or proxy.
Only use your own trusted deployment
and files. The picker checks URL shape,
not the identity of the file creator.
The directory still lists only UDID
while phone verification is pending.
