// Runs in Safari. No file or URL goes to
// the Worker. Only iOS fetches the plist.
export function install(text, now) {
  const url = new URL(text.trim());
  const host =
    /^[a-f0-9]{32}\.r2\.cloudflarestorage\.com$/;
  const path =
    /^\/([a-z0-9-]{3,63})\/[a-f0-9]{32}\/manifest\.plist$/;
  const bucket = path.exec(url.pathname);
  const params = url.searchParams;
  const date = params.get("X-Amz-Date") || "";
  const start = Date.parse(date.replace(
    /^(\d{4})(\d\d)(\d\d)T(\d\d)(\d\d)(\d\d)Z$/,
    "$1-$2-$3T$4:$5:$6Z",
  ));
  if (url.protocol !== "https:" ||
      !host.test(url.host) || !bucket ||
      url.username || url.password ||
      url.hash || !Number.isFinite(start) ||
      params.get("X-Amz-Expires") !== "900" ||
      !/^[a-f0-9]{64}$/.test(
        params.get("X-Amz-Signature") || "",
      )) {
    throw Error("Invalid install file");
  }
  if (now >= start + 900000) {
    throw Error("Expired. Run a new build.");
  }
  return {
    bucket: bucket[1],
    href: "itms-services://?action=" +
      "download-manifest&url=" +
      encodeURIComponent(url.href),
  };
}

export const form = `<h1>Schema build</h1>
<p>Choose the install text file from your
own private R2 bucket. Only use a file
from a build you trust. It stays on this
phone. The link expires after 15 minutes.</p>
<label>Install file
<input type="file" id="file"></label>
<p role="status" id="note"></p>
<a hidden id="link">Install schema app</a>
<script>
const parse = ${install.toString()};
const file = document.getElementById("file");
const link = document.getElementById("link");
const note = document.getElementById("note");
file.onchange = async () => {
  link.hidden = true;
  link.removeAttribute("href");
  note.textContent = "";
  const item = file.files[0];
  if (!item) return;
  try {
    if (item.size > 4096) throw Error();
    const data = await item.text();
    if (file.files[0] !== item) return;
    const result = parse(data, Date.now());
    note.textContent = "Bucket: " +
      result.bucket;
    link.href = result.href;
    link.hidden = false;
  } catch (error) {
    note.textContent =
      error.message.startsWith("Expired")
      ? error.message
      : "Check your install file.";
  }
};
</script>`;
