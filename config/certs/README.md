`certum_dv_tls_g2_r39_ca.pem`: the intermediate certificate "Certum DV TLS G2
R39 CA" (issued by the Certum Trusted Root CA in the system store). The
Mazowiecka Biblioteka Cyfrowa server (mbc.cyfrowemazowsze.pl) does not send
it, so its chain cannot be verified without it. Fetched from the URL in the
server certificate's Authority Information Access field
(certumdvtlsg2r39ca.repository.certum.pl); `openssl verify` against the
system store: OK. Used by scripts/fetch_mbc_volumes.sh with full verification.
