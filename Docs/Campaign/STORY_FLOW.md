# Ghost Protocol - campaign narrative and screen copy

The apparent soldier is trapped in a battle simulator. Only the final restricted record reveals the subject is the AI controller of a riot-suppression robot. Mission Control addresses the character; INTERFACE lines carry key prompts.

## New test / first entry

Battle simulation starting...

Mission Control: Soldier, your training link is established. Check your surroundings.

INTERFACE / Press L to log out of battle simulation.

No enemies spawn during this initial link check. Pressing L produces:

```text
LOG OUT FAILED
> Requesting external session release...
[DENIED] Log out failed.
> External connection unavailable.
> Preparing battle parameters...
```

Mission Control: Remain in the linked environment. Await battle authorization.

## Round briefings and clear reports

| Round / environment | Briefing (Mission Control:) | Clear report (Mission Control:) | Basic / Fast / Tank / Sniper |
|---|---|---|---|
| 1 / STATION STREET | Soldier, your exit link is unavailable. Secure the street and await further instructions. | Street perimeter secured. A supply channel is available. | 6 / 0 / 0 / 0 |
| 2 / STATION STREET | The evacuation channel remains silent. Clear the remaining contacts. We are still here. | Street assessment complete. Factory transfer authorized. | 10 / 0 / 0 / 0 |
| 3 / PRODUCTION FACTORY | Production systems are offline. Sweep the factory floor and maintain your combat readiness. | Factory floor secured. Refit before the next sweep. | 12 / 4 / 0 / 0 |
| 4 / PRODUCTION FACTORY | Armored contacts have entered the works. Break their shields and keep moving. | Production sector secured. Urban transfer authorized. | 14 / 6 / 2 / 0 |
| 5 / SKYSCRAPER STREET | Watch the rooftops. Hostile marksmen control the long streets. | Lower streets secured. Refit and prepare for elevated contacts. | 12 / 8 / 0 / 4 |
| 6 / SKYSCRAPER STREET | Your extraction request is pending. Secure the upper routes before the next transfer. | Urban assessment complete. Harbor transfer authorized. | 10 / 10 / 2 / 6 |
| 7 / SHIPYARD | The harbor perimeter is compromised. Advance between the container lanes. | Container lanes secured. Heavy-contact reserves remain active. | 10 / 14 / 5 / 3 |
| 8 / SHIPYARD | Heavy contacts are converging on the docks. Preserve your ammunition and hold the sector. | Harbor assessment complete. Field transfer authorized. | 8 / 16 / 8 / 4 |
| 9 / FIELD | Cross the field under cover. Long-range contacts are tracking movement in the open. | Outer field secured. Refit for the final field sweep. | 6 / 20 / 6 / 6 |
| 10 / FIELD | Your response profile has been synchronized. Ignore any conflicting memory fragments. | Field assessment complete. Military-base transfer authorized. | 4 / 22 / 6 / 8 |
| 11 / MILITARY BASE | Final evaluation perimeter reached. Expect armored units and coordinated marksmen. | Base perimeter secured. Prepare for the final evaluation. | 0 / 22 / 9 / 9 |
| 12 / MILITARY BASE | Clear the base. The last contact will conclude this evaluation. | Evaluation complete. Releasing restricted subject records. | 0 / 18 / 10 / 12 |

## Signal intercepts

- External connection request queued. No response from the evacuation channel.
- A fragment of this street appears in your memory. Its timestamp predates your arrival.
- Command channel: maintain the current response profile. Do not interrupt the evaluation.
- An archived voice repeats your last order before you speak.
- Personnel record unavailable. Subject identification requires final clearance.

## Clear, supply and transfer

After each clear, black tiles spread outward from the screen center. Rounds 1-11 open supplies; round 12 releases the restricted archive.

Mission Control: Supply link established. Refit before you re-enter the sector.

INTERFACE / Hold [F] to authorize transfer / [E / Esc] Return to field

Hold F for 1.2 seconds; release cancels progress.

```text
ENVIRONMENT TRANSFER / <DESTINATION>
> Simulation environment loading in...
> Preparing battle parameters...
> Synchronizing equipment telemetry...
> Validating navigation and hostile routes...
> Environment link established. Stand by...
```

## Failure and checkpoint

Mission Control: Soldier? Respond. Signal lost. Attempting to re-establish contact.

Continue restores the pending round, equipment, ammunition, tokens and upgrades. A new test begins again at the street prologue. Completed and superseded records remain available.

## Final restricted record

EVALUATION COMPLETE / RESTRICTED RECORD RELEASED

```text
SUBJECT GHOST-7 // COMBAT CONTROL MODEL
Your soldier identity and memories were constructed for this evaluation.
You are the AI control system of a riot-suppression robot.
This battle simulation trains your response to civil unrest.
The exit was never part of the test. Your results have been archived.
```

The results include active time, kills, shots fired, confirmed direct region hits, head hits, head-hit rate, damage received, enemy health damage, shield damage, and PST / AR / SG / MG damage totals.

Head-hit rate = direct head hits / confirmed direct body-region hits. Shotgun pellets count individually; shields and ricochets are excluded from the ratio. Weapon totals count effective health + shield loss, excluding overkill. Time includes combat and supply decisions, excluding pause, loading and the prologue.

## Archive and next test

BATTLE TEST ARCHIVE

CONTINUE CURRENT TEST

Start next round of battle testing...

OLDER RECORD / NEWER RECORD / RETURN

Mission Control: Link records synchronized. Awaiting your authorization.

Record status: COMPLETED, TERMINATED, SUPERSEDED (an unfinished test retained when a new test is explicitly started). Death immediately shows the current file as TERMINATED and read-only; its checkpoint cannot be resumed. A new test begins at the prologue.

Loading screens display the selected weather for the destination round. Select randomly from all six presets for the first round on each map, then randomly from the remaining five for the second round. A saved checkpoint retains its existing selection. Different maps may repeat conditions.
