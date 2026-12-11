async function configureDownloads() {
  const iso = document.getElementById("download-button");
  const checksum = document.getElementById("checksum-link");
  const note = document.getElementById("release-note");
  const source = document.getElementById("source-link");

  try {
    const response = await fetch(new URL("release.json", document.baseURI));
    if (!response.ok) return;
    const config = await response.json();
    if (!/^[\w.-]+\/[\w.-]+$/.test(config.repository || "")) return;

    source.href = `https://github.com/${config.repository}`;
    if (!/^v[\w.-]+$/.test(config.release || "")) {
      disableDownloads(iso, checksum);
      note.textContent = "The first ISO is not published yet. Check back after the first release.";
      return;
    }

    const base = `https://github.com/${config.repository}/releases/latest/download`;
    iso.href = `${base}/nova-linux-amd64.iso`;
    iso.removeAttribute("download");
    iso.removeAttribute("aria-disabled");
    checksum.href = `${base}/SHA256SUMS`;
    checksum.removeAttribute("download");
    checksum.removeAttribute("aria-disabled");
    note.textContent = "Latest stable release · Debian 13 Trixie · Verify with SHA-256.";
  } catch {
    note.textContent = "Local download links point to site/downloads/. A built ISO must be there to download.";
  }
}

function disableDownloads(iso, checksum) {
  for (const link of [iso, checksum]) {
    link.href = "#download";
    link.removeAttribute("download");
    link.setAttribute("aria-disabled", "true");
  }
}

configureDownloads();
