# Task tree

Source: `console/src/styles/components.css` (`.tree`, `.tn-item`), `console/src/routes/Feature.svelte`. Token: `card`.

A feature's tasks as a timeline: one spine down the middle of the column, a status node on it per task, and the task cards hanging off alternately left and right so the two sides stay balanced. Order is task order top to bottom. The node's ring takes the task's status colour and holds its status mark; a short stub joins node to card. Under 760px the spine moves to the left edge and every card sits on the right. Cards enter from their own side and glide when the order changes.
Used in: feature.
