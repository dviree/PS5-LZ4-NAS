#!/usr/bin/env python3
"""Install the pinned Forge CLI and NG runtime during the container build.

The release's bare static CLI is checksum-verified (not the GUI).
Keep licenses and the runtime's corresponding source alongside the binaries.
"""
import hashlib
import platform
from pathlib import Path
import shutil
import urllib.request

VERSION = '0.6.4'
REF = 'fa201d26d61104e0b26b0905adb28e35d91269d1'
ASSETS = {
    'x86_64': ('x86-64', 'cc3cd6d3e42ed4b78306100ba5ceeff9ef9f9149b8ba1d56ddb539570c603b1f'),
    'aarch64': ('arm64', '83c233dc4ba82d0e28513b567e39130d0bfef78e3244282690e25a8c3221b1f2'),
}
NG_SHA = '7ca61afc444f0b44d2f005506dde16cb43e74dae4b1e045323b291b8db1c3d5d'
SOURCE_SHA = 'cba0c355f2d66bb902e5f88ae8dccdd2955778f89482037cf347739e69e25f2b'


def download(url, target, digest=None):
    req = urllib.request.Request(url, headers={'User-Agent': 'PS5-LZ4-NAS-build'})
    with urllib.request.urlopen(req, timeout=120) as response, target.open('wb') as output:
        shutil.copyfileobj(response, output)
    if digest and hashlib.file_digest(target.open('rb'), 'sha256').hexdigest() != digest:
        target.unlink()
        raise RuntimeError(f'checksum mismatch: {target.name}')


def install(bin_dir=Path('/usr/local/bin'), data_dir=Path('/opt/ps5lz4')):
    arch, sha = ASSETS[platform.machine()]
    bin_dir.mkdir(parents=True, exist_ok=True)
    licenses = data_dir / 'licenses' / 'ps5-dump-forge'
    licenses.mkdir(parents=True, exist_ok=True)
    target = bin_dir / 'ps5-dump-forge'
    download(f'https://github.com/quer3q/ps5-dump-forge/releases/download/v{VERSION}/ps5-dump-forge-cli-{VERSION}-linux-{arch}', target, sha)
    target.chmod(0o755)
    raw = f'https://raw.githubusercontent.com/quer3q/ps5-dump-forge/{REF}'
    download(raw + '/vendor/ampr-emu-ng/libSceAmpr.sprx', data_dir / 'libSceAmpr-ng.sprx', NG_SHA)
    download(raw + '/vendor/ampr-emu-ng/ampr-emu-ng-0.5.1-src.tar.gz', licenses / 'ampr-emu-ng-0.5.1-src.tar.gz', SOURCE_SHA)
    for source, name in [('LICENSE', 'LICENSE'), ('THIRD-PARTY-NOTICES.md', 'THIRD-PARTY-NOTICES.md'),
                         ('vendor/ampr-emu-ng/README.md', 'ampr-emu-ng.md')]:
        download(raw + '/' + source, licenses / name)
    (licenses / 'SOURCE.txt').write_text(f'PS5 Dump Forge v{VERSION}: https://github.com/quer3q/ps5-dump-forge/tree/v{VERSION}\nRuntime provenance: https://github.com/quer3q/ps5-dump-forge/tree/{REF}/vendor/ampr-emu-ng\n')


if __name__ == '__main__':
    install()
