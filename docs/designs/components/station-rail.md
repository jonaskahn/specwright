# Station rail

Source: `console/src/styles/components.css` (`.rail`, `.stn`), `console/src/routes/Home.svelte`. Token: `station-rail`.

The signature. Six columns, one per station a feature passes (Shape, Spec, Review, Plan, Build, Done), joined by a line through their nodes. Each shows the count of features standing there in the condensed figure face, its name, and one note: "n blocked" in danger, or "n need you" in accent. A station with work has a filled ink node, with a person waiting an accent node, Done a green one, an empty station a hollow node and a muted zero. Each is a button that opens Features filtered to that station. Under 900px it wraps to three columns and the line is dropped.
Used in: home.
