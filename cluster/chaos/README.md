# Chaos drill (and how to film it)

The claim on my portfolio is "pull a node and the site stays up." This proves it on camera.

`bash ~/Portfolio/cluster/chaos/drill.sh pi2` walks through it with a pause before every step.
It only drills a Raspberry Pi. The mini PC is the control plane and holds the site's data, so pulling
it *would* take the site down, and the video should say so honestly (it's the known single point of
failure; a second control-plane node is the fix).

## Shot list (about 90 seconds)

1. **The rack**: the three machines, lights on. One line: "Three nodes. My website runs on them."
2. **Screen**: terminal left, `graysoncodes.org/status/` right. Run the drill and start the site check.
3. **Pull the plug** on the Pi (or let the script drain it). Show the Pi going dark.
4. **Screen**: pods rescheduling, the site check still printing `200`, the node going *NotReady* on /status/,
   the Discord/phone alert arriving.
5. **Plug it back in**: the node rejoins, pods spread back, the status page goes green.
6. End card: "0 failed requests" (the script prints the count) + graysoncodes.org/case-studies/homelab/.

Upload to YouTube (unlisted is fine), then link it from the homelab case study and the /hire page.
