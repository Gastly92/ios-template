// Only public schema releases we host.
// Keys are GitHub repository names.
const apps = new Map([
  ["one-hundo", {
    title: "One Hundo Schema",
    bundle: "com.gastly92.onehundo.schema",
  }],
]);

const root = (repo) =>
  "https://github.com/Gastly92/" + repo +
  "/releases/download/schema-install/";

export const links = [...apps].map(
  ([repo, app]) =>
    `<p><a href="/install/${repo}">` +
    `${app.title}</a></p>`,
).join("");

const unavailable = () => new Response(
  "Schema build unavailable. Run the " +
  "app’s Schema build workflow first.",
  { status: 503 },
);

const headers = {
  "cache-control": "no-store",
  "x-content-type-options": "nosniff",
};

export async function install(url, page) {
  const [, , repo, file, ...rest] =
    url.pathname.split("/");
  const app = apps.get(repo);
  if (!app || rest.length ||
      (file && file !== "manifest.plist" &&
        !/^schema-[0-9]+-[0-9]+\.ipa$/.test(file))) {
    return new Response("Not found", {
      status: 404,
    });
  }
  const base = url.origin + "/install/" + repo;
  if (!file) {
    const link = "itms-services://?action=" +
      "download-manifest&url=" +
      encodeURIComponent(base + "/manifest.plist");
    return page(`<h1>${app.title}</h1>
<p>This separate app initializes the
Development schema. Use a registered
iPhone signed in to iCloud.</p>
<p><a href="${link}">Install</a></p>
<p>Open it on Wi-Fi, verify the schema in
CloudKit Console and delete the app.</p>`);
  }

  try {
    const meta = await fetch(
      root(repo) + "schema.json",
    );
    if (!meta.ok) return unavailable();
    const { bundle, version, asset } =
      await meta.json();
    if (bundle !== app.bundle ||
        typeof version !== "string" ||
        !/^[0-9]+(\.[0-9]+){0,2}$/.test(version) ||
        typeof asset !== "string" ||
        !/^schema-[0-9]+-[0-9]+\.ipa$/.test(asset)) {
      return unavailable();
    }
    if (file === "manifest.plist") {
      return new Response(
        manifest(app, version, base + "/" + asset),
        { headers: {
          ...headers,
          "content-type": "application/xml",
        } },
      );
    }
    if (file !== asset) return unavailable();
    const ipa = await fetch(root(repo) + asset);
    if (!ipa.ok) return unavailable();
    return new Response(ipa.body, {
      headers: {
        ...headers,
        "content-type": "application/octet-stream",
      },
    });
  } catch {
    return unavailable();
  }
}

const manifest = (app, version, ipa) =>
  `<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC
  "-//Apple//DTD PLIST 1.0//EN"
  "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>items</key>
  <array>
    <dict>
      <key>assets</key>
      <array>
        <dict>
          <key>kind</key>
          <string>software-package</string>
          <key>url</key>
          <string>${ipa}</string>
        </dict>
      </array>
      <key>metadata</key>
      <dict>
        <key>bundle-identifier</key>
        <string>${app.bundle}</string>
        <key>bundle-version</key>
        <string>${version}</string>
        <key>kind</key>
        <string>software</string>
        <key>title</key>
        <string>${app.title}</string>
      </dict>
    </dict>
  </array>
</dict>
</plist>`;
