# Split panel

Source: pilot (`aside.panel`). Token: `split-panel`.

A sticky glass panel (`{rounded.xl}`) on the right, scrolling on its own, below the main column under 1320px. Tabs "This feature" and "Decisions N" (a segmented control).
- This feature: title, status, the slip for the decision that needs a person, open questions, waits for, needed by, and "Open the feature".
- Decisions: the group's decisions, blocking first, then most impact.
- Answer flow for a decision slip: fill, Check (runs on a throwaway copy; 700ms busy state), "Checked on a copy" with Confirm, then Confirm removes it from the list, shows "Answered" and a 7s toast with Undo, which restores the decision and the typed text. An empty answer shows an inline `role=alert` error and sets `aria-invalid`. A copy-for-agent fallback stays available.
- Switching feature or tab cross-fades the content.
Used in: delivery-room.
