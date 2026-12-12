# Codex yield-in-call replay with idle sleep inhibited

In the b677ed6 release matrix, the Codex author run produced a valid
prompt. Playback asked for a colour and resumed on the reply. Its log
contained the expected lines, but the harness did not complete before
the stalled subprocess was stopped. The first replay also stopped
after a successful tool call.

The Mac's power log records idle sleep at 01:27:25, 02:01:51 and
02:18:52 UTC. These times coincide with the pauses in the original
run and its first replay. In the original run the final write
completed at 02:01:51, just as the host returned to sleep.

The exact generated prompt played twice with idle sleep inhibited
for the command. Both runs passed.
