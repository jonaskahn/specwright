# Motion

Tokens in [DESIGN.md](../../DESIGN.md#motion). Profile for every screen: operating, level 1 (feedback).

- Press: buttons scale to 0.97 in 120ms.
- Navigation thumb: background and shadow ease over 220ms with `--ease-std`.
- Drawer, peek and toast: translate over 220ms with `--ease-out`.
- Logo: rotates 45deg on hover (360ms), the only decorative move.
- Loading: skeletons breathe (opacity), no sweep.
- Live runs pulse by opacity.
- Reduced motion: every transition and animation is off. No signature moment.
