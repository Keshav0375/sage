"""Copy the S-K1 stub and apply the smallest gzip addition. argv: source, destination."""

import sys

with open(sys.argv[1]) as handle:
    text = handle.read()


def sub(old, new):
    global text
    assert text.count(old) == 1, old
    text = text.replace(old, new)


sub("import base64\n", "import base64\nimport gzip\n")
TYPE = '        self.send_header("Content-Type", "application/json")\n'
LENGTH = '        self.send_header("Content-Length", str(len(data)))\n'
sub(
    TYPE + LENGTH,
    TYPE
    + '        if "gzip" in self.headers.get("Accept-Encoding", ""):\n'
    + "            data = gzip.compress(data)\n"
    + '            self.send_header("Content-Encoding", "gzip")\n'
    + LENGTH,
)

with open(sys.argv[2], "w") as handle:
    handle.write(text)
