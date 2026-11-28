# Changelog

## 1.2.0 — 2026-11-28

### Features

- Use US spelling throughout the interface

## 1.1.0 — 2026-11-20

### Features

- Accept units in typed values, such as 5mm in a scene set to inches
- Only add smooth by angle and weighted normal modifiers to objects without them present
- Add context-aware prediction to the object mode Create menu
- Add context-aware prediction to the edit mode (vertex, edge, and face) Create menus
- Align primitives to the 3D cursor by default, and to the view with Alt
- Enter edit mode after creating a vertex
- Predict vertex and edge bevel operators when the selected objects have a limit (group or attribute) they can use
- Show the error popup when a tool fails unexpectedly

### Bug Fixes

- Keep the active property's dot filled while typing a value with Shift held
- Skip linked data when syncing names
- Allow the escape key to cancel a modal operator while navigation mode is enabled
- Keep only a real Smooth by Angle modifier when soft applying all modifiers

## 1.0.3 — 2026-11-05

Maintenance release.

## 1.0.2 — 2026-11-03

Maintenance release.

## 1.0.1 — 2026-10-24

### Bug Fixes

- Load only one copy when the add-on is installed from two repositories

## 1.0.0 — 2026-10-17

### Features

- Add preferences for theme colours, the overlay and mouse controls
- Add set vertex distance, set edge length and set quad size
- Add interactive edge and vertex bevels
- Add interactive booleans, with tools to duplicate, disconnect and remove their utils
- Add mesh attribute, vertex group and edge mark tools
- Add interactive lattice and simple deform
- Add path extrude, revolve, solidify and sweep
- Add ID materials, a lighting rig, and naming, remesh and triangulate tools
- Add vertex, plane and cube primitives aligned to the view or the 3D cursor
- Add linear array, circular array and mirror
- Add viewport toggles and tools to show, capture and remove utils
- Add smooth by angle and weighted normals
- Add weld and planar decimate
- Add shape drawing, geometry lift, path smooth, alignment and origin tools
- Add tools to apply, delete and toggle every modifier on the selection
- Add the create, modify and scene menus, with modifier recall
- Add shortcuts for the menus and util toggles
