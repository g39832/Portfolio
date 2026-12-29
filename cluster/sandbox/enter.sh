#!/bin/bash
# ttyd runs this for every browser tab: enter.sh <lab>. Each lab has its own home folder under
# /work (kept on a volume) and its own tmux server, so closing the tab or losing signal on the
# phone doesn't lose your place: opening the lab again picks up where you were.
LABS="linux bash python sql git k8s net containers docker security backups ci iac projects pi campus"
lab="${1:-}"
case " $LABS " in
  *" $lab "*) ;;
  *)
    echo "Pick a lab:"
    PS3="Number: "
    select lab in $LABS; do [ -n "$lab" ] && break; done
    [ -n "$lab" ] || exit 0 ;;
esac
export LAB="$lab" HOME="/work/$lab" SANDBOX=/opt/sandbox KUBECONFIG=/work/.kube/config
"$SANDBOX/prep.sh" "$lab" || exit 1
# Opening a terminal counts as "studied today" for the Discord reminder (k8s/56-course-reminder.yaml).
mkdir -p /work/.course && date +%s > /work/.course/term-seen 2>/dev/null
cd "$HOME" || exit 1
# campus is a server of its own. The outer tmux gives up its Ctrl+B there, so the tmux lesson can use it.
if [ "$lab" = campus ]; then
  "$SANDBOX/campus" up || { read -rp "Press Enter to close. "; exit 1; }
  exec tmux -L campus -f "$SANDBOX/tmux.conf" new-session -A -s campus "$SANDBOX/campus login" \; set -g prefix None \; set -g status off
fi
exec tmux -L "$lab" -f "$SANDBOX/tmux.conf" new-session -A -s "$lab" "bash --rcfile $SANDBOX/bashrc -i"
