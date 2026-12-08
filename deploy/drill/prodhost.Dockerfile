# syntax=docker/dockerfile:1.7
# The operations drill's stand-in for the production HOST's SSH side (deploy/drill/README.md):
# the three restricted accounts with their forced commands, exactly as host/setup-host.sh and
# host/authorized_keys.example set them up on RHEL. Drill only; never deployed.
FROM debian:bookworm-slim@sha256:e67eeead736ff7bbe258ef088bff683635c561b1fcfefad0806c1df4ab49ce0e
RUN apt-get update \
 && apt-get install -y --no-install-recommends openssh-server rsync python3 \
 && rm -rf /var/lib/apt/lists/* \
 && groupadd --gid 10001 argos \
 && for u in argos-pull argos-receipt argos-restore; do \
      useradd --create-home --home-dir /var/lib/$u --gid argos --shell /bin/bash $u \
      && passwd -l $u >/dev/null && install -d -m 0700 -o $u -g argos /var/lib/$u/.ssh; \
    done \
 && install -m 0755 "$(command -v rrsync || echo /usr/share/doc/rsync/support/rrsync)" /usr/local/bin/rrsync \
 && mkdir -p /run/sshd
COPY deploy/production/host/argos-receive-receipt /usr/local/bin/argos-receive-receipt
RUN chmod 0755 /usr/local/bin/argos-receive-receipt && cat >> /etc/ssh/sshd_config <<'CONF'
# As host/setup-host.sh, plus StrictModes off for the drill's bind-mounted key files.
StrictModes no
Match User argos-pull,argos-receipt,argos-restore
    AuthenticationMethods publickey
    PasswordAuthentication no
    PermitTTY no
    AllowTcpForwarding no
    AllowAgentForwarding no
    X11Forwarding no
    PermitTunnel no
CONF
CMD ["/bin/sh", "-c", "ssh-keygen -A && exec /usr/sbin/sshd -D -e"]
