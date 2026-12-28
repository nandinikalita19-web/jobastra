#!/bin/bash
# Some official sites forget to send the middle certificate. This fetches it from the address printed
# in the site's own certificate and uses it only if it is signed by a root this computer already trusts.
: > extra-ca.pem
for h in "$@"; do
  leaf=$(timeout 20 openssl s_client -connect "$h:443" -servername "$h" </dev/null 2>/dev/null | openssl x509 2>/dev/null) || continue
  url=$(openssl x509 -noout -text <<<"$leaf" | grep -oP 'CA Issuers - URI:\K\S+' | head -1)
  [ -n "$url" ] || continue
  curl -fsSL --max-time 20 "$url" -o /tmp/i.bin || continue
  openssl x509 -inform DER -in /tmp/i.bin -out /tmp/i.pem 2>/dev/null || openssl x509 -in /tmp/i.bin -out /tmp/i.pem 2>/dev/null || continue
  if openssl verify -CApath /etc/ssl/certs /tmp/i.pem >/dev/null 2>&1; then cat /tmp/i.pem >> extra-ca.pem; echo "certificate chain completed: $h"; else echo "not trusted: $h"; fi
done
exit 0
