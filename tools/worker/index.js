import { form } from "./schema.js";

const privacy = {
  "cache-control": "no-store",
  "referrer-policy": "no-referrer",
  "x-content-type-options": "nosniff",
};

const page = (body) =>
  new Response(
    `<!doctype html>
<meta name="viewport"
  content="width=device-width">
<title>iOS Template</title>
<style>
  body { font: 17px -apple-system,
    sans-serif; margin: 24px; }
  code { font-size: 15px;
    word-break: break-all; }
  a, button { font-size: 17px; }
</style>
${body}`,
    {
      headers: {
        ...privacy,
        "content-type":
          "text/html; charset=utf-8",
      },
    },
  );

const profile = (origin) =>
  `<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC
  "-//Apple//DTD PLIST 1.0//EN"
  "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>PayloadType</key>
  <string>Profile Service</string>
  <key>PayloadVersion</key>
  <integer>1</integer>
  <key>PayloadIdentifier</key>
  <string>com.gastly92.iostemplate.udid</string>
  <key>PayloadUUID</key>
  <string>83898A88-B894-4271-A442-ADECF64B9CB8</string>
  <key>PayloadDisplayName</key>
  <string>iOS Template: device ID</string>
  <key>PayloadDescription</key>
  <string>Sends this iPhone's device ID to show it to you. No other device details are requested.</string>
  <key>PayloadContent</key>
  <dict>
    <key>URL</key>
    <string>${origin}/reply</string>
    <key>DeviceAttributes</key>
    <array>
      <string>UDID</string>
    </array>
  </dict>
</dict>
</plist>`;

// The reply is a signed plist; its text
// sits inside as is.
const readID = (text) => {
  const match = text.match(
    /<key>UDID<\/key>\s*<string>([a-f0-9-]+)<\/string>/i,
  );
  return match?.[1];
};

const result = `<h1>Device ID</h1>
<p><code id="udid"></code></p>
<button hidden>Copy UDID</button>
<p id="status">No device ID received.
  <a href="/udid">Try again</a></p>
<p>If the profile remains, remove it in
  Settings → General → VPN &amp; Device
  Management.</p>
<script>
  const id = location.hash.slice(1);
  history.replaceState(null, "", "/done");
  if (/^[a-f0-9-]+$/i.test(id)) {
    const button =
      document.querySelector("button");
    const note =
      document.getElementById("status");
    document.getElementById("udid")
      .textContent = id;
    note.textContent = "";
    button.hidden = false;
    button.onclick = async () => {
      try {
        await navigator.clipboard
          .writeText(id);
        note.textContent = "Copied";
      } catch {
        note.textContent =
          "Touch and hold the ID to copy.";
      }
    };
  }
</script>`;

export default {
  async fetch(request) {
    const url = new URL(request.url);
    if (request.method === "POST" &&
        url.pathname === "/reply") {
      const id = readID(await request.text());
      if (!id) {
        return new Response("Missing UDID", {
          status: 400, headers: privacy,
        });
      }
      // iOS opens a 301 in Safari. Keep
      // the ID out of the next HTTP request.
      return new Response(null, {
        status: 301,
        headers: {
          ...privacy,
          location: url.origin + "/done#" + id,
        },
      });
    }
    if (request.method === "GET") {
      switch (url.pathname) {
        case "/":
          return page(`<h1>iPhone tools</h1>
<p><a href="/udid">Find your UDID</a></p>`);
        case "/schema": {
          const res = page(form);
          res.headers.set(
            "content-security-policy",
            "default-src 'none'; " +
            "style-src 'unsafe-inline'; " +
            "script-src 'unsafe-inline'; " +
            "base-uri 'none'; " +
            "frame-ancestors 'none'; " +
            "form-action 'none'",
          );
          return res;
        }
        case "/udid":
          return page(`<h1>Find your UDID</h1>
<p>Open this page in Safari on your iPhone.
  The unsigned profile asks iOS to send
  your device ID to this site so you can
  copy it. The Worker does not save it.</p>
<p><a href="/profile">Download profile</a></p>
<p>In Settings, tap <b>Profile Downloaded</b>.
  Check the profile and destination before
  tapping <b>Install</b>. Return to Safari
  to copy your ID.</p>`);
        case "/profile":
          return new Response(
            profile(url.origin),
            {
              headers: {
                ...privacy,
                "content-type":
                  "application/x-apple-aspen-config",
              },
            },
          );
        case "/done":
          return page(result);
      }
    }
    return new Response("Not found", {
      status: 404,
    });
  },
};
