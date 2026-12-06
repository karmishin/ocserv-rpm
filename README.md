# ocserv for Enterprise Linux

RPM packaging of [ocserv](https://ocserv.openconnect-vpn.net/) for
AlmaLinux / Rocky / RHEL 9 and 10.

## Install

Download the signing key and verify its fingerprint (should be
`DC4E073E4B3A0AB8274A660F10AE4C24EC1B4BA5`):

```bash
curl -fsSLO https://pkgs.karmishin.com/RPM-GPG-KEY-karmishin
gpg --show-keys RPM-GPG-KEY-karmishin
```

Import the key, add the repo and install the package:

```bash
rpm --import RPM-GPG-KEY-karmishin
dnf install -y epel-release dnf-plugins-core
dnf config-manager --add-repo https://pkgs.karmishin.com/rpm/karmishin.repo
dnf config-manager --save --setopt=epel.excludepkgs=ocserv
dnf install -y ocserv
```

On AlmaLinux 10's `x86_64_v2` variant, add
`https://pkgs.karmishin.com/rpm/karmishin-x86_64_v2.repo` instead.

You can also download the RPM from [releases](../../releases) page and install it manually.

## Differences from Fedora's spec

This package is based on 
[Fedora rawhide's meson spec](https://src.fedoraproject.org/rpms/ocserv/blob/19aceb80f8e603abe2606394646dd6d52fc71c2d/f/ocserv.spec).
- `tls-priorities` follows the system crypto policy
- TLS 1.0/1.1 no longer accepted
- `ocserv.conf` is based on upstream's sample config
- `ocserv-genkey` isn't run on start
- OIDC auth enabled
- Bundled `llhttp`
- Prebuilt man pages from the tarball
- On EL9 the `ocserv` user is created with `%sysusers_create_compat`
- `openpgpverify` is replaced with `%gpgverify`
- Dropped `pam-guard-page.patch` (already in 1.6.0)
- Backported [upstream MR !644](https://gitlab.com/openconnect/ocserv/-/merge_requests/644):
  `route = default` in a per-user or per-group file no longer breaks logins
  with `restrict-user-to-routes`

## Building

```bash
dnf install -y epel-release dnf-plugins-core rpm-build rpmdevtools
dnf config-manager --set-enabled crb
spectool -g -C SOURCES SPECS/ocserv.spec
dnf builddep -y SPECS/ocserv.spec
rpmbuild -ba --define "_sourcedir $PWD/SOURCES" SPECS/ocserv.spec
```

On AlmaLinux 10's x86_64_v2 variant, add `--target x86_64_v2` to `rpmbuild`.
