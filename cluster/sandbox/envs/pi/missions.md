# Real Pi (SSH)
This lab is a jump box: ssh pi5 logs you in to the Pi 5 and ssh pi2 to the Pi 4, as grayson with your normal Pi password. Everything you run there is real: kubectl with full admin rights, sudo, your network labs (lab start 1), the Portfolio repo in ~/Portfolio.

Be as careful here as at your desk. The other labs are the safe places to experiment.

Opening this tab logs you in to the Pi 5 by itself. The first time it asks your Pi password once to save this lab's login key there; after that, no password. For the Pi 4, run pi-key pi2 once. If you end up back here (prompt starts with [pi] /work/pi), you're on the jump box, not the Pi: ssh pi5 to go back in.

Docker works on both Pis without sudo once you've run the setup script there (see cluster/README.md, "Docker on the Pis themselves"): bash ~/Portfolio/cluster/docker/setup-docker.sh --check shows it's all good. That's the Pi's REAL Docker, with Uptime Kuma and the network labs in it; the docker lab has a private one to break.
