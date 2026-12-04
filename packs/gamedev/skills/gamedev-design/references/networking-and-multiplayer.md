# Networking and multiplayer

Start with the shared player experience. Capture supported player counts, whether play is local or online, and what happens when someone cannot join or stay connected. A stack skill can explain how to implement it; the user decides which compromises fit the game.

## Who can change the world?

For each state that players share, name who can change it, which participants receive it and what they should see when a request fails. An input may ask to claim a shared object; the authority decides who got it. A player's local prediction can show a response early, but cannot award the object twice. Keep information a player should not know off that player's client.

Compare player-hosted and dedicated sessions if both could work. Ask what advantage the host gets, whether the session survives the host leaving, and what the team can operate. Treat an offline mode or same-screen co-op as its own path; it does not prove a networked session works.

## What must stay in sync?

Separate durable state from momentary effects. A late joiner needs the current room, scores and objectives, not the sounds and animations that played before they arrived. For state that must survive reconnect, name its owner and lifetime. Decide what happens to actions in flight if they arrive twice or after the player disconnects.

Name the response that must look immediate and the one that must wait for confirmation. Set a latency and loss range to test. Say what a correction looks like and when play should pause, degrade or end. If the design considers lockstep or rollback, ask how long players can wait for input, what may be predicted, and which state must reproduce after a correction. For replay files or the requirements of a deterministic simulation, use `game-architecture.md`.

## What does joining or leaving look like?

Describe what players see when joining is delayed, rejected, or allowed after play begins. Decide whether reconnect restores the same participant or creates a new one. State what others see during a disconnect, who keeps any progress, and what happens when the host is gone. Check cancellation while joining as well as a clean retry. Do not promise recovery until the session owner and resume state are known.

## What proves the design has a buildable check?

Pick the smallest session that can show the difference between the authority and a remote player's view. Name which view supplies each piece of evidence. A recording from the host alone cannot show what a remote player saw.

| Situation | Evidence to ask for |
|---|---|
| Two players act on one shared object | The authority accepts at most one claim; both views converge on the result. |
| One player joins late | Their first settled view matches current shared state without replaying obsolete effects. |
| A connection drops during an action | The authority applies that action at most once; after reconnect, the player sees the accepted state or an explicit failure. |
| Delay or loss exceeds the supported range | The build shows the specified correction, notice or exit rather than silently accepting conflicting results. |

Use these checks for state and outcomes. Use `gamedev-playtest` for the human network-feel verdict. Record unresolved product calls with their owner in the GDD; leave transport, replication and test tooling to the project architecture and stack skill.
