# syntax=docker/dockerfile:1.7
# The backup container (architecture §17.1, §17.4; D-099, D-100): a nightly, consistent dump of
# MySQL, encrypted to the owner's offline public key with age before it is written to the
# local backup volume, from which staging pulls it. mysqldump comes from the same MySQL
# release as the server; age is the official release, checked against pinned SHA-256 sums.

FROM python:3.13.18-slim-bookworm@sha256:f0fa218d5b06f9b9235024fa061cde2cb141f726de52134471053d2d9b5324a3 AS age
ARG TARGETARCH
RUN python3 - <<'PY'
import hashlib, io, os, tarfile, urllib.request
arch = os.environ.get("TARGETARCH", "amd64")
sums = {
    "amd64": "7df45a6cc87d4da11cc03a539a7470c15b1041ab2b396af088fe9990f7c79d50",
    "arm64": "57fd79a7ece5fe501f351b9dd51a82fbee1ea8db65a8839db17f5c080245e99f",
}
url = f"https://github.com/FiloSottile/age/releases/download/v1.2.1/age-v1.2.1-linux-{arch}.tar.gz"
data = urllib.request.urlopen(url, timeout=60).read()
if hashlib.sha256(data).hexdigest() != sums[arch]:
    raise SystemExit("age: checksum mismatch")
with tarfile.open(fileobj=io.BytesIO(data)) as tar:
    for name in ("age/age", "age/age-keygen"):
        member = tar.getmember(name)
        with open("/usr/local/bin/" + name.split("/")[1], "wb") as out:
            out.write(tar.extractfile(member).read())
        os.chmod("/usr/local/bin/" + name.split("/")[1], 0o755)
PY

FROM mysql:8.4.13@sha256:32e5836cf9530d670b55a27114f647c7d6bca27efacb87b47f83b41e7362c378
COPY --from=age /usr/local/bin/age /usr/local/bin/age-keygen /usr/local/bin/
COPY deploy/images/backup/backup.sh /usr/local/bin/argos-backup
RUN chmod 0755 /usr/local/bin/argos-backup
USER mysql:10001
ENTRYPOINT ["/usr/local/bin/argos-backup"]
CMD ["run"]
