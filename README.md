# ocserv for Enterprise Linux

RPM packaging of [ocserv](https://ocserv.openconnect-vpn.net/) for
AlmaLinux / Rocky / RHEL 9 and 10 (including AlmaLinux 10 x86_64_v2).

## Install

Download the RPM for your architecture and `RPM-GPG-KEY-ocserv` from the
[Releases](../../releases) page.

Verify the key's fingerprint (should be `DC4E073E4B3A0AB8274A660F10AE4C24EC1B4BA5`):

```bash
gpg --show-keys RPM-GPG-KEY-ocserv
```

Import the key and install the package:

```bash
rpm --import RPM-GPG-KEY-ocserv
dnf install -y epel-release
dnf install -y --setopt=localpkg_gpgcheck=1 ./ocserv-1.6.0-1.2.el10.x86_64.rpm
```

To keep EPEL's older ocserv from replacing this build:

```bash
dnf config-manager --save --setopt=epel.excludepkgs=ocserv
```

## Differences from Fedora's spec

This package is based on 
[Fedora rawhide's meson spec](https://src.fedoraproject.org/rpms/ocserv/blob/19aceb80f8e603abe2606394646dd6d52fc71c2d/f/ocserv.spec).
- OIDC auth enabled
- Bundled `llhttp`
- Prebuilt man pages from the tarball
- On EL9 the `ocserv` user is created with `%sysusers_create_compat`
- `openpgpverify` is replaced with `%gpgverify`
- Dropped `pam-guard-page.patch` (already in 1.6.0)
- `Release: 1.N%{?dist}`, so this build wins over an EPEL build of the same
  version

## Building

```bash
dnf install -y epel-release dnf-plugins-core rpm-build rpmdevtools
dnf config-manager --set-enabled crb
spectool -g -C SOURCES SPECS/ocserv.spec
dnf builddep -y SPECS/ocserv.spec
rpmbuild -ba --define "_sourcedir $PWD/SOURCES" SPECS/ocserv.spec
```

On AlmaLinux 10's x86_64_v2 variant, add `--target x86_64_v2` to `rpmbuild`.
