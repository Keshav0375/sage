#!/usr/bin/env bash
# Throwaway CA and leaf certificates: 1 intermediate, 2 intermediates, wrong host name.
set -e
mkdir -p "$1"
cd "$1"
printf 'basicConstraints=critical,CA:TRUE\nkeyUsage=critical,keyCertSign,cRLSign\nsubjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid\n' >ca.ext
leafext() { printf 'basicConstraints=CA:FALSE\nextendedKeyUsage=serverAuth\nsubjectAltName=DNS:%s\nauthorityKeyIdentifier=keyid\n' "$1" >"$2"; }
sign() { # name issuer extfile
  openssl req -newkey rsa:2048 -nodes -keyout "$1.key" -out "$1.csr" -subj "/CN=t15q-$1" 2>/dev/null
  openssl x509 -req -sha256 -in "$1.csr" -CA "$2.pem" -CAkey "$2.key" -CAcreateserial -days 2 -extfile "$3" -out "$1.pem" 2>/dev/null
}
openssl req -x509 -sha256 -newkey rsa:2048 -nodes -keyout root.key -out root.pem -days 2 -subj /CN=t15q-root 2>/dev/null
sign int1 root ca.ext
sign int2 int1 ca.ext
leafext fa-t15q-stub leaf.ext
leafext other.invalid wrong.ext
sign leaf1 int1 leaf.ext
sign leaf2 int2 leaf.ext
sign wrong int1 wrong.ext
cat leaf1.pem int1.pem >chain1.pem
cat leaf2.pem int2.pem int1.pem >chain2.pem
cat wrong.pem int1.pem >chainw.pem
chmod 644 ./*
openssl verify -CAfile root.pem -untrusted int1.pem leaf1.pem
cat int1.pem int2.pem >ints.pem
openssl verify -CAfile root.pem -untrusted ints.pem leaf2.pem
