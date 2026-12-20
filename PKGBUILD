# SPDX-License-Identifier: GPL-2.0-or-later
# Local build: clone the repository, then run makepkg from its root.
pkgname=redmibook-tm2309-dkms
pkgver=0.1.2
pkgrel=1
# Driver rebuilt and verified for Linux 7.2.x / 7.3.x.
_modulever=0.1.1
pkgdesc='TM2309 four OEM modes, two software presets and WMI DKMS quirk'
arch=('x86_64')
url='https://github.com/zsanya322-maker/redmibook-tm2309-linux-modes'
license=('GPL-2.0-or-later')
depends=('dkms' 'python' 'python-pyqt6' 'power-profiles-daemon' 'polkit')
optdepends=('linux-headers: headers matching a supported 7.2.x or 7.3.x linux kernel')
source=('bitland-mifs-wmi.c' 'Makefile' 'dkms.conf'
        'mode-control.py' 'profile-control.py' 'fullspeed-helper.py'
        'presets-helper.py' 'redmibook-presets.service'
        'redmibook-modes' 'redmibook-modes.desktop' 'LICENSE')
# Source hashes are populated when preparing the release.
sha256sums=(
  '988c6eabe7504ee56d20f829b5c1203958e272aacbe36d6add6f34cba9ca1d65'
  'fca736a332c46d25a3e5e4c95cd26debac56add496ad8a5d58b38de4f5bbe77d'
  'a80b99f847223acce5b4b28a2c9270ddc80040c4e58e290903ee33a968828cfb'
  '8f2e0ba4e3d0b15c2af2bfdcd9b58a54c75cbf71bbff4159f937433083a980e3'
  '846547513c521fd17ffe7f2cdf01d54321d867ee8ded513566f8d20f9884bf92'
  '9aee02054e143d4bfb2dc1a95c4efdb1921db1e9b6c7ecae18b4db15473eb285'
  '0a50fd61d50416c050ece2fe45b7f4bb0a5314425065868ecd407b80c51d1d62'
  'dbecae3a6a7e65bd83239cca0c2da6311f7775b20034303ec4f78ab4f96e5175'
  'd408409231136bdbba62432f802b308915dcabd4029ea43e59a176ea7773e93b'
  'd4e4266fdec29d87fd7c73385bf811f6f1cfcd3978ee57a7c92d3b76c732c03f'
  'a5c87579eae94763551028fce310636daf1223647439325f853c7a0123dfb553'
)

package() {
  local module_dir="$pkgdir/usr/src/bitland-mifs-tm2309-$_modulever"
  local app_dir="$pkgdir/usr/lib/redmibook-tm2309"
  install -Dm644 "$srcdir/bitland-mifs-wmi.c" "$module_dir/bitland-mifs-wmi.c"
  install -Dm644 "$srcdir/Makefile" "$module_dir/Makefile"
  install -Dm644 "$srcdir/dkms.conf" "$module_dir/dkms.conf"
  for file in mode-control.py profile-control.py fullspeed-helper.py presets-helper.py; do
    install -Dm644 "$srcdir/$file" "$app_dir/$file"
  done
  install -Dm644 "$srcdir/redmibook-presets.service" "$pkgdir/usr/lib/systemd/system/redmibook-presets.service"
  install -Dm755 "$srcdir/redmibook-modes" "$pkgdir/usr/bin/redmibook-modes"
  install -Dm644 "$srcdir/redmibook-modes.desktop" \
    "$pkgdir/usr/share/applications/redmibook-modes.desktop"
  install -Dm644 "$srcdir/LICENSE" "$pkgdir/usr/share/licenses/$pkgname/LICENSE"
}
