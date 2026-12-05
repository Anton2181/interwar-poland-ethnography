#!/bin/bash
# Download gazetteer volumes from the Mazowiecka Biblioteka Cyfrowa (dLibra
# zip: PDF + DjVu) and keep the PDF.  Arguments: edition:directory ...
# TLS is verified; the server omits its intermediate certificate, which is
# supplied from config/certs (see the README there).
cd "$(dirname "$0")/.."
CA=$(mktemp); cat /root/.ccr/ca-bundle.crt /etc/ssl/certs/ca-certificates.crt config/certs/certum_dv_tls_g2_r39_ca.pem > "$CA" 2>/dev/null
for arg in "$@"; do
  ed=${arg%%:*}; d=data/raw/skorowidz1921/${arg#*:}
  [ -f "$d/volume.pdf" ] && { echo "$d: present"; continue; }
  mkdir -p "$d"
  for try in 1 2 3; do
    curl -sS -L -m 1800 --cacert "$CA" -A 'Mozilla/5.0 (research)' -o "$d/volume.zip" \
      "https://mbc.cyfrowemazowsze.pl/Content/$ed/download/" -w "$ed %{http_code} %{size_download}\n" && break
    sleep $((30 * try))
  done
  x=$(mktemp -d); unzip -q -o "$d/volume.zip" 'PDF/*' -d "$x" && mv "$x"/PDF/*.pdf "$d/volume.pdf" && rm -f "$d/volume.zip"
  rm -rf "$x"
  printf 'GUS, Skorowidz miejscowości Rzeczypospolitej Polskiej (1921 census), %s.\nDigital copy: Mazowiecka Biblioteka Cyfrowa, dLibra edition %s,\nhttps://mbc.cyfrowemazowsze.pl/dlibra/publication/edition/%s (digitised by the Centralna Biblioteka Statystyczna; public domain per MBC).\nDownloaded %s from https://mbc.cyfrowemazowsze.pl/Content/%s/download/ (zip; PDF kept).\n' \
    "${arg#*:}" "$ed" "$ed" "$(date -u +%F)" "$ed" > "$d/SOURCE.txt"
  sleep 5
done
rm -f "$CA"
echo FETCH_MBC_DONE
