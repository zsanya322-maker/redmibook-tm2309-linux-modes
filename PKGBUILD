# SPDX-License-Identifier: GPL-2.0-or-later
# Local build: clone the repository, then run makepkg from its root.
pkgname=redmibook-tm2309-dkms
pkgver=0.1.1
pkgrel=1
# Driver ABI/version is unchanged in the application-only update.
_modulever=0.1.0
pkgdesc='TM2309 four OEM modes, two software presets and WMI DKMS quirk'
arch=('x86_64')
url='https://github.com/zsanya322-maker/redmibook-tm2309-linux-modes'
license=('GPL-2.0-or-later')
depends=('dkms' 'python' 'python-pyqt6' 'power-profiles-daemon' 'polkit')
optdepends=('linux-headers: headers matching a supported 7.2.x linux kernel')
source=('bitland-mifs-wmi.c' 'Makefile' 'dkms.conf'
        'mode-control.py' 'profile-control.py' 'fullspeed-helper.py'
        'presets-helper.py' 'redmibook-presets.service'
        'redmibook-modes' 'redmibook-modes.desktop' 'LICENSE')
# Source hashes are populated when preparing the release.
sha256sums=(
  'e0ad8f404ef30324862834e5652983a8328f7f20aa7c7eca78920a75bb9ce1ef'
  'fca736a332c46d25a3e5e4c95cd26debac56add496ad8a5d58b38de4f5bbe77d'
  'e964611b5aa397b138fd4c18e15a3b36c86af56470580a7518e7d2eb5839be2c'
  '3f0495e080d794638998d1ee418069b78b042a4cdf997067cecd59f90f5c4182'
  'c74842eed9f17a4f7f2a03160b71fd46e72cf844a7449b0f756c7ef6eeea4319'
  'd65117809b8c0fd25524429de6202a7c3755718b385a6f8e0e682d952a10e0dd'
  '60fdcacd0f028de4f62ed29ea736f273c7d2264d63b7fab367a09e64bc8711a7'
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
