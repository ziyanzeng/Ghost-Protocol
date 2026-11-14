# Mouse sensitivity defaults — November 13, 2026

Both axes now default to 0.1 after user playtesting. Updated CombatController / PlayerPreferences class defaults, Settings slider initial values and Restore defaults; existing SaveGame preferences are preserved. The incremental generator and existing regression expectations are synchronized.

The three changed Blueprint assets compiled during authoring. A fresh editor process ran the existing settings/reload suite: **21/21 passed**, including actual UMG reset delegates returning 0.1 on both sliders and saved settings surviving restart. The user preference file was backed up before testing and restored byte-for-byte afterward. This is a focused parameter-change regression, not a new combat/balance acceptance run.
