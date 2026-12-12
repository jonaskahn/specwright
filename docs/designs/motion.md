# Motion

Tokens in [DESIGN.md](../../DESIGN.md#motion). Profile: operating, with springs on touch.

- Press: buttons, chips, segmented buttons and cards scale to 0.965 on press (80ms) and spring back (450ms) from the live value, so a second press mid-flight is never blocked.
- Thumb: the segmented-control thumb slides to the pressed option on a 500ms spring. It does not animate on first paint.
- Theme: colours ease over 240ms instead of flashing.
- Panel: switching feature or tab cross-fades the panel's children over 160ms.
- Toast: arrives with a short rise and holds 7s with Undo.
- Loading: skeleton cards breathe (opacity), no sweep.
- Reduced motion: no scale, no thumb slide, no toast slide and no pulse. The short cross-fades stay at near zero. The panel and toast fall back to opacity only.
- Reduced transparency and increased contrast: glass becomes a solid surface with a full edge.
