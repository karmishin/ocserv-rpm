# ocserv for EL9 and EL10 (AlmaLinux / Rocky / RHEL), including AlmaLinux 10's
# x86_64_v2 variant (build with --target x86_64_v2 on that variant).
#
# Based on Fedora's rawhide spec:
# https://src.fedoraproject.org/rpms/ocserv/blob/19aceb80f8e603abe2606394646dd6d52fc71c2d/f/ocserv.spec
#
# Build options:  --without check     skip the test suite
#                 --without oidc      build without OpenID Connect support
#                 --with root_tests   also run the tests that need root, netns and
#                                     a working tun device (CAP_SYS_ADMIN +
#                                     CAP_NET_ADMIN)

%bcond_without check
%bcond_without oidc
%bcond_with root_tests

%global _hardened_build 1

# SHA-512 of Source0; checked in %%prep before the signature.
%global tarball_sha512 1dafe01f18159b890e8dd5f24a5d3637702c26457eca3900e71ae391f665976b63cee60c6141dabcfc3b5f7991c600ce7b769b2a897bb2ad207c6e8e70c8e774

Name:		ocserv
Version:	1.6.1
# 1.N so this build wins over an EPEL build of the same version
Release:	1.1%{?dist}
Summary:	OpenConnect SSL VPN server

# ocserv and PCL: GPL-2.0-or-later; ccan htable and gnulib: LGPL-2.1-or-later;
# inih: BSD-3-Clause; ccan list and llhttp: MIT; other ccan modules: CC0-1.0
License:	GPL-2.0-or-later AND LGPL-2.1-or-later AND BSD-3-Clause AND MIT AND CC0-1.0
URL:		https://ocserv.openconnect-vpn.net/
Source0:	https://www.infradead.org/ocserv/download/%{name}-%{version}.tar.xz
Source1:	https://www.infradead.org/ocserv/download/%{name}-%{version}.tar.xz.sig
Source2:	gpgkey-1F42418905D8206AA754CCDC29EE58B996865171.gpg
Source3:	ocserv.conf
Source4:	ocserv.service
Source5:	ocserv-pamd.conf
Source8:	ocserv-genkey
Source9:	ocserv-script
Source11:	ocserv.sysusers
# (Fedora's pam-guard-page.patch is upstream since 1.6.0.)

# Test-only: the syslog LD_PRELOAD shim misses __syslog_chk() under
# -D_FORTIFY_SOURCE, failing test-cert-opt-pass in distro builds.
Patch0:		ocserv-syslog-shim-fortify.patch

BuildRequires:	gcc
BuildRequires:	meson
BuildRequires:	gnupg2
BuildRequires:	systemd-rpm-macros
BuildRequires:	libxcrypt-devel
BuildRequires:	gnutls-devel
BuildRequires:	nettle-devel
BuildRequires:	pam-devel
BuildRequires:	protobuf-c-devel
BuildRequires:	libnl3-devel, krb5-devel, libtasn1-devel, gperf, libtalloc-devel
BuildRequires:	libev-devel, radcli-devel, lz4-devel, readline-devel
BuildRequires:	libmaxminddb-devel
BuildRequires:	systemd, systemd-devel
BuildRequires:	liboath-devel
BuildRequires:	libseccomp-devel
%if %{with oidc}
BuildRequires:	cjose-devel, jansson-devel, libcurl-devel
%endif
%if %{with check}
BuildRequires:	iproute, ipcalc, openconnect, gnutls-utils
BuildRequires:	jq, nftables, nmap-ncat, iperf3, iputils
# without these the PAM tests (test-pam*, test-pass-pam-acct) aren't even
# registered. test-gssapi* still skips: gssntlmssp isn't packaged for EL.
BuildRequires:	pam_wrapper, nss_wrapper
# The test PAM stacks use pam_permit.so. On EL10 pam-devel only pulls in
# pam-libs, and the modules live in pam, which minimal images lack.
BuildRequires:	pam
%if %{with root_tests}
# test-replay and haproxy-proxyproto* skip without these, but when run as
# root they need netns + tun, so only pull them in for privileged builds
BuildRequires:	tcpdump, haproxy, vim-common
# radius* need a RADIUS server (radiusd), test-year-2038 needs faketime,
# ac-aes*-gcm-cipher check the openconnect version through pkg-config
BuildRequires:	freeradius, libfaketime, openconnect-devel
# test-occtl-fd-inherit finds the workers with pgrep and fails without it;
# the fw-ocserv* tests enable forwarding in their namespaces with sysctl
BuildRequires:	procps-ng
%endif
BuildRequires:	uid_wrapper
# Fedora skips socket_wrapper on aarch64 (seccomp concerns); on EL9 the full
# cwrap suite passes there, and test-oidc-code-flow requires it.
BuildRequires:	socket_wrapper
%endif

Recommends:	gnutls-utils
Recommends:	iproute
Recommends:	nftables
Recommends:	pam
# For occtl country resolution
Recommends:	libmaxminddb

%if 0%{?rhel} && 0%{?rhel} < 10
# rpm < 4.19 doesn't create users from sysusers.d files itself, so the
# pre scriptlet does it on EL9
Requires(pre):		shadow-utils
%endif
%{?systemd_requires}

#gnulib is bundled. See https://fedorahosted.org/fpc/ticket/174
Provides:	bundled(gnulib)
#CCAN is bundled. See https://fedorahosted.org/fpc/ticket/364
Provides:	bundled(bobjenkins-hash) bundled(ccan-container_of)
Provides:	bundled(ccan-htable) bundled(ccan-list)
Provides:	bundled(ccan-check_type) bundled(ccan-build_assert)
Provides:	bundled(pcl)
Provides:	bundled(inih)
# Upstream's default. The system llhttp is older (EPEL 9: 9.2.1, EL10: 9.1.3),
# and its soname (libllhttp.so.<major>.<minor>) changes on minor upgrades.
Provides:	bundled(llhttp) = 9.4.3

%description
OpenConnect server (ocserv) is an SSL VPN server. Its purpose is to be a
secure, small, fast and configurable VPN server. It implements the OpenConnect
SSL VPN protocol, and has also (currently experimental) compatibility with
clients using the AnyConnect SSL VPN protocol. The OpenConnect VPN protocol
uses the standard IETF security protocols such as TLS 1.2, and Datagram TLS
to provide the secure VPN service.

%prep
# 1. Must be the exact tarball this spec was reviewed against (same SHA-512 as
#    Fedora's dist-git `sources` file). Update together with Version.
echo '%{tarball_sha512}  %{SOURCE0}' | sha512sum -c -
# 2. Must be signed by the upstream maintainer's release key: Nikos
#    Mavrogiannopoulos, 1F42 4189 05D8 206A A754 CCDC 29EE 58B9 9686 5171
#    (the same key Fedora and Debian ship; upstream's download page names 96865171).
%{gpgverify} --keyring='%{SOURCE2}' --signature='%{SOURCE1}' --data='%{SOURCE0}'

%autosetup -p1

%build
%meson \
	-Dlocal-llhttp=true \
	-Dsystemd=enabled \
%if %{with oidc}
	-Doidc-auth=enabled \
%endif
%if %{without check}
	-Dtests=false \
%endif
%if %{without root_tests}
	-Droot-tests=false \
	-Dtun-tests=false \
%endif
	%{nil}
%meson_build

%install
install -D -p -m 644 %{SOURCE5} %{buildroot}%{_sysconfdir}/pam.d/ocserv
install -D -p -m 644 %{SOURCE3} %{buildroot}%{_sysconfdir}/ocserv/ocserv.conf
install -D -p -m 644 doc/profile.xml %{buildroot}%{_localstatedir}/lib/ocserv/profile.xml
install -D -p -m 755 %{SOURCE8} %{buildroot}%{_sbindir}/ocserv-genkey
install -D -p -m 755 %{SOURCE9} %{buildroot}%{_bindir}/ocserv-script
install -D -p -m 644 %{SOURCE4} %{buildroot}%{_unitdir}/ocserv.service
install -D -p -m 644 %{SOURCE11} %{buildroot}%{_sysusersdir}/ocserv.conf
install -d -m 755 %{buildroot}%{_sysconfdir}/pki/ocserv/public
install -d -m 755 %{buildroot}%{_sysconfdir}/pki/ocserv/cacerts
install -d -m 700 %{buildroot}%{_sysconfdir}/pki/ocserv/private
%meson_install

%if %{with check}
%check
%meson_test
%endif

%pre
%if 0%{?rhel} && 0%{?rhel} < 10
%sysusers_create_compat %{SOURCE11}
%endif

%post
%systemd_post ocserv.service

%preun
%systemd_preun ocserv.service

%postun
%systemd_postun_with_restart ocserv.service

%files
%license COPYING
%license src/ccan/licenses/CC0 src/ccan/licenses/LGPL-2.1 src/ccan/licenses/BSD-MIT
# the bundled llhttp and inih
%license src/llhttp/LICENSE src/inih/LICENSE.txt
%doc AUTHORS NEWS README.md doc/README-radius.md
%if %{with oidc}
%doc doc/README-oidc.md
%endif

%dir %{_localstatedir}/lib/ocserv
%dir %{_sysconfdir}/ocserv
%config(noreplace) %{_sysconfdir}/ocserv/ocserv.conf
%config(noreplace) %{_sysconfdir}/pam.d/ocserv
%config(noreplace) %{_localstatedir}/lib/ocserv/profile.xml
# ocserv-genkey's certificates
%dir %{_sysconfdir}/pki/ocserv
%dir %{_sysconfdir}/pki/ocserv/public
%dir %{_sysconfdir}/pki/ocserv/cacerts
%dir %attr(0700,root,root) %{_sysconfdir}/pki/ocserv/private

%{_mandir}/man8/ocserv.8*
%{_mandir}/man8/occtl.8*
%{_mandir}/man8/ocpasswd.8*

%{_bindir}/ocpasswd
%{_bindir}/occtl
%{_bindir}/ocserv-script
%{_libexecdir}/ocserv-fw
%{_sbindir}/ocserv
%{_sbindir}/ocserv-worker
%{_sbindir}/ocserv-genkey
%{_unitdir}/ocserv.service
%{_sysusersdir}/ocserv.conf

%changelog
* Sun Dec 06 2026 Mikhail Karmishin <mikhail@karmishin.com> - 1.6.1-1.1
- Update to 1.6.1
- Drop ocserv-default-route-no-routes.patch (upstream)
- Rebase ocserv.conf on 1.6.1's sample.config
- Bundled llhttp is now 9.4.3
- BuildRequire procps-ng for the root tests (pgrep, sysctl)

* Fri Dec 04 2026 Mikhail Karmishin <mikhail@karmishin.com> - 1.6.0-1.4
- Backport upstream fix for per-user/group default routes (MR !644)
- route = 0.0.0.0/0 requests the default route again (IPv6 included)
- Every full tunnel sends X-CSTP-Tunnel-All-DNS: true

* Thu Dec 03 2026 Mikhail Karmishin <mikhail@karmishin.com> - 1.6.0-1.3
- TLS 1.0/1.1 no longer accepted
- Default tls-priorities to @SYSTEM:%%SERVER_PRECEDENCE
- Rebase ocserv.conf on upstream's sample.config
- ocserv.service: follow upstream's unit (/run/ocserv.pid, no syslog.target)
- ocserv-genkey: no longer run by default, add error reporting
- Own the /etc/pki/ocserv directories
- Drop PACKAGE-LICENSING

* Mon Nov 30 2026 Mikhail Karmishin <mikhail@karmishin.com> - 1.6.0-1.2
- Build for EL10 (x86_64, x86_64_v2, aarch64)
- ocserv-genkey: fall back to uname -n when hostname is missing

* Sun Nov 22 2026 Mikhail Karmishin <mikhail@karmishin.com> - 1.6.0-1.1
- Update to 1.6.0 for EL9
- Enable OIDC auth
- Drop pam-guard-page.patch (upstream)
- Use socket_wrapper on aarch64 too
- Use the bundled llhttp 9.4.1
