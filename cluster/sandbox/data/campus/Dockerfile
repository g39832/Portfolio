# The campus server: the student's own Linux server for the degree courses. The `campus` command builds
# it inside the lab's private Docker. It boots systemd like a real server, but it is NOT privileged:
# it can't see the real machine's disks, load kernel modules or change the real network.
FROM debian:trixie-slim
# The slim image throws manual pages away. A Linux course needs them, so keep them and put back the missing ones.
RUN rm -f /etc/dpkg/dpkg.cfg.d/docker \
 && apt-get update \
 && apt-get install -y --no-install-recommends \
      systemd systemd-sysv dbus cron sudo man-db manpages manpages-dev info less nano vim tmux tree file bc jq xxd \
      procps psmisc lsof strace htop iproute2 iputils-ping dnsutils netcat-openbsd curl wget ca-certificates \
      openssh-server rsync gzip bzip2 xz-utils zip unzip acl attr e2fsprogs fdisk util-linux logrotate \
      gcc libc6-dev make python3 shellcheck bash-completion locales apt-utils \
 && apt-get install -y --reinstall --no-install-recommends coreutils bash grep sed tar findutils mawk passwd login util-linux mount hostname dpkg apt \
 && sed -i 's/# en_US.UTF-8/en_US.UTF-8/' /etc/locale.gen && locale-gen \
 && mandb -q
COPY make-class.py /usr/local/lib/class/make-class.py
RUN python3 /usr/local/lib/class/make-class.py /srv/class \
 && useradd -m -s /bin/bash -G sudo student && echo 'student:student' | chpasswd \
 && echo 'student ALL=(ALL) NOPASSWD: ALL' > /etc/sudoers.d/student && chmod 440 /etc/sudoers.d/student \
 && chmod 755 /home/student && install -d -o student -g student /home/student/work \
 && printf 'export EDITOR=nano PATH="$PATH:/usr/sbin:/sbin"\n' >> /home/student/.bashrc \
 && sed -i '1i umask 022' /etc/profile /etc/bash.bashrc \
 && rm -f /etc/update-motd.d/* /etc/motd \
 && systemctl mask tmp.mount systemd-udevd.service systemd-logind.service getty.target console-getty.service systemd-networkd-wait-online.service >/dev/null 2>&1 \
 && rm -f /etc/ssh/ssh_host_*
# Fresh SSH host keys on each new server, not the same ones baked into the image.
RUN printf '[Unit]\nDescription=Make SSH host keys\nBefore=ssh.service\nConditionPathExists=!/etc/ssh/ssh_host_ed25519_key\n[Service]\nType=oneshot\nExecStart=/usr/bin/ssh-keygen -A\n[Install]\nWantedBy=multi-user.target\n' > /etc/systemd/system/ssh-hostkeys.service \
 && systemctl enable ssh-hostkeys.service ssh.service cron.service >/dev/null 2>&1
ENV LANG=en_US.UTF-8
STOPSIGNAL SIGRTMIN+3
CMD ["/sbin/init"]
