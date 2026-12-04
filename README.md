# Velcrypt Download Manager (VDM)

A lightweight Linux desktop download manager built with Python, PySide6 and aria2.

**Alpha scope**
- Add HTTP/HTTPS/FTP/SFTP URLs
- Multi-connection downloads through aria2
- Pause, resume and remove tasks
- Live progress, speed and ETA
- Download directory and connection settings
- SQLite-free first Alpha: aria2 owns task persistence (`--save-session`)

## Requirements

- Debian 12 (Bookworm) or another Linux distribution
- Python 3.11+
- aria2
- PySide6

## Install on Debian 12

```bash
sudo apt update
sudo apt install aria2 python3-venv python3-pip
cd velcrypt-download-manager
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
python -m vdm
```

The app starts a local aria2 daemon automatically and communicates with it over
JSON-RPC on `127.0.0.1:6800`. It does not expose the RPC server to the LAN.

## Configuration

The default download directory is `~/Downloads`. Settings are stored under
`~/.config/velcrypt-download-manager/`.

## Notes

- Multi-connection speed depends on server support for HTTP Range requests and
  the server's own limits. More connections do not guarantee faster downloads.
- Some hosts require cookies, authentication, or browser headers; these are not
  implemented in Alpha.
- Use this software only for content you are authorized to download.

## Development

```bash
python -m compileall vdm
```

## Roadmap

- [x] Alpha foundation: GUI, aria2 RPC, add/pause/resume/remove, progress
- [ ] Download queue and categories
- [ ] Browser integration
- [ ] Scheduler and speed limiter
- [ ] Checksum verification
- [ ] Debian package and signed releases

## License

MIT. See [LICENSE](LICENSE).
