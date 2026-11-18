# Relay

A modifier and data-first modeling toolkit for Blender. Most tools are interactive modal operators: each one adds a modifier, or edits mesh data, and draws its settings over the viewport while the user adjusts them. A modifier that Relay created can be recalled later from the Modify menu and edited again.

The shared conventions in `tooling/agents/conventions.md` apply here too. Read them before changing anything:

@tooling/agents/conventions.md


## Layout

```
ext_relay/
├── __init__.py               METADATA and HOST, then the common.bootstrap call
├── blender_manifest.toml
├── ext.toml                  year, the native crate, its platforms and the files the zip includes
├── rust-toolchain.toml       the Rust release every machine and CI builds with
├── assets/
│   ├── geometry_nodes.blend  the node groups behind the Geometry Nodes tools
│   └── blender_assets.cats.txt
├── modules/
│   ├── native/               the Rust crate and the typed stubs for its module
│   ├── config/               constants, and the defaults and limits of every preference
│   ├── icons/                the ID material swatches and their preview collection
│   ├── preferences/          RelayPreferences, its tabs, and the typed accessors for its settings
│   ├── lib/                  helpers tied to Relay's tools: utils, grids, sketches, lights, gizmos, audits
│   ├── core/                 the modal operator base and its mixins, overlay properties, the overlay, recall
│   ├── adjust/ … stack/      feature groups, one family of operators each
│   ├── predict/              the Create menu's predictors and operator table
│   ├── ui/                   the Create, Modify and Scene menus and their submenus
│   └── postload/             the keymap
├── tests/                    pytest, the Blender tests
├── common/                   ← ext_common (submodule)
└── tooling/                  ← ext_tooling (submodule, never shipped)
```

The feature groups are `adjust`, `bevel`, `boolean`, `data`, `deform`, `extrude`, `peripheral`, `primitive`, `replicate`, `scene`, `shade`, `simplify`, `sketch` and `stack`. They all keep the default `ORDER` of 0.

The native module holds the prediction analysers, which `src/lib.rs` adds with `common::register`, and `version()`, which the General tab shows. Relay ships one zip per platform, each with its own binary, and Blender must restart after an update before the new binary loads.


## Rules for This Repository

- **Generic code goes in `common`.** Geometry, picking, drawing, units, mesh, object and modifier helpers live there. `lib` keeps only what belongs to Relay's own tools.
- **Constants go in `config`.** That includes every preference's default, range and label, which `preferences` builds its properties from.
- **Preferences are read through their accessors:** `theme_color`, `overlay_setting` and `modal_setting` in `preferences`, which go through `common.preferences.get_preferences(RelayPreferences)`.
- **Every operator idname, menu and node group name is permanent.** See Compatibility in the conventions. Relay also stores these names in users' files, so they are permanent too:
  - the mesh attributes it creates, named `Relay_<Domain>Attribute` by `common.attributes.attribute_base_name` with `config.attributes.ATTRIBUTE_PREFIX`. They are an exception to the conventions' `<prefix>_<name>` pattern, because users see and work with these attributes directly, unlike an attribute such as `uven_stack` that only the extension uses;
  - the `relay_asset` tag on its node groups, and the `relay_silhouette` stash on screens.
- **Node groups only change in Blender.** `assets/geometry_nodes.blend` is a binary file. Edit and save it in Blender 4.5, the minimum version, because a node group saved by a newer Blender may not load in an older one. Each node group is named `Relay.<Name>` and carries a `relay_asset` custom property, `{"name": "Relay.<Name>"}`. Relay finds its groups by that tag, never by name, so a new group without it fails to load.


## Testing

- **The Blender tests** (`tests/test_blender_*.py`) install the working tree into a throwaway profile on each of `BLENDER_MIN` and `BLENDER_LATEST`, and run each test's script in a background Blender, through `ext_tooling`'s harness (see the conventions). They skip if neither variable is set. Relay's own helpers are in `tests/relay_scenes.py`: the test meshes, `fingerprint`, which records everything a tool can change in the scene, and `drive`, which sends a tool its events in the 3D Viewport.
- **What they cover:**
  - what the Create menu predicts for each shape of selection, in `test_blender_predictions.py`;
  - what Relay registers, that the native module loads and what the General tab shows with and without it, every poll message in each tested state, and every menu and preferences tab drawn in each mode;
  - every one-shot operator, on scenes built for it;
  - every interactive tool, driven through its events with its drawing recorded. Each setting is stepped, then the tool is finished, and again cancelled, which must leave the scene's fingerprint as it was. The picking tools pick real elements, and each modifier is recalled through its Modify menu entry;
  - typed input, stepping, resetting, Ctrl dragging and navigation, and what each preference changes.
  - that a finished operator and an opened menu are counted for the usage stats, and `wm.relay_call_menu` is not.
- **Snapshots.** `tests/snapshots/registration.json` holds everything Relay registers, and `polls.json` every poll message. `create-menu.json` holds what the Create menu lists in each tested state with predictions off, which the tools submenu must list too. With predictions on, the test checks each prediction against the button its submenu draws for the same tool. `modal-<version>.json` holds what each interactive tool leaves once its settings are stepped, one file per Blender minor version, because a Geometry Nodes modifier's own fields differ between versions. If a change is intended, rewrite them with `EXT_UPDATE_SNAPSHOTS=1` and check the diff.
- **The smoke test** installs the zip into a throwaway profile on `BLENDER_MIN` and `BLENDER_LATEST`. Build the native module first. It checks that Relay registers and unregisters cleanly, and that every preference survives a restart.
- **pytest without Blender** loads the native module with `tooling.lib.native.load_binary`, so build it first with `build_native.py`. `tests/test_native_module.py` checks that the stubs declare exactly what the binary exports, and the parameters of `version()`. Each analyser's stub is imported from `common`, which checks its members and parameters, and the analysers' own tests are in `common` too.
- **Geometry and maths** can be checked headlessly, as the conventions describe. Most of it lives in `common` and is tested there.
- **Checked by hand** in a running Blender: how the overlay, the viewport indicators and the highlights look, and picking with a real mouse.


## How the Modules Fit Together

### Modal Operators

- **`core.BaseModalOperator`** is the base of every interactive tool. It is assembled from mixins in `core/base_modal_operator_*.py`, one per concern: properties, stages, typed input, navigation, the overlay, viewport drawing, mesh analysis, mesh audits, picking, modifier fields and recall. `ModalOperatorSurface` in `base_modal_operator_protocol.py` declares every member the mixins share, and the type checker holds the assembled class to it.
- **Settings** are declared as `overlay_properties`, a dict of `Numeric`, `OptionsList`, `Toggle`, `Static` and `Action` instances from `core/property_*.py`. Each `invoke` works on copies of them in `properties_state`. A property can be hidden with `visible_when` or limited to some of the operator's `STAGES`.
- **Hooks.** A subclass overrides `_on_invoke`, `_on_property_change`, `_on_cancel`, `_on_finish` and, as it needs them, `_on_pick`, `_on_alternate_pick`, `_on_mouse_move`, `_on_undo`, `_on_retract`, `_on_action` and `_draw_viewport_content`. The base handles the events, the overlay, typed input and teardown.
- **Shortcut letters** come from each property's label, avoiding X (reset), Z (undo) and M (mesh analysis). A property can fix its own letter with `shortcut`.
- **Typed input** starts with a digit, `.` or `-`. After that, every letter but X and Z, and `'` and `"`, goes into the value instead of running a shortcut, so a length or angle can name its unit (`5mm`, `1'6"`, `90d`). `common.units` parses it.
- **Registration.** A modal operator registers with `core.register_modal_operator`, which adds the shared recall properties to its annotations.
- **Simple operators** that need no overlay subclass `core.BaseOperator`.
- **Errors.** The `invoke` and `modal` of `BaseModalOperator`, and the `invoke` of `BaseOperator`, are decorated with `common.errors.reports_errors`, which reports an unexpected exception and cancels the operator. A modal tool is torn down through `_abort` first, so its overlay and draw handlers are removed.

### Modifier Operators

- **`core.ModifierModalOperator`** adds a modifier to each selected object, writes the properties to it as they change, and removes it on cancel. A subclass sets `MODIFIER_FIELDS`, which maps property keys to modifier fields, and implements `_create_modifier`.
- **Geometry Nodes tools** set `NODE_GROUP` and `MODIFIER_KIND = ModifierKind.NODES`. Their `MODIFIER_FIELDS` name the group's input sockets, which are mapped to socket identifiers once the modifier exists. `lib.assets` loads the group from `assets/geometry_nodes.blend` the first time it is used.
- **Smart placement.** `SMART_PLACEMENT_RULES` decide where in the stack a new modifier goes, such as after the last bevel.
- **Fields outside the map.** Fields an operator sets by hand go in `EXTRA_SNAPSHOT_FIELDS`, so a cancel restores them.
- **Recall.** `recall_modifier_type` and `can_be_recalled` decide which existing modifiers an operator can reopen. The Modify menu lists them through `core.recall`. Ctrl-clicking an entry deletes the modifier, and the operator's `_on_delete` removes any util that the modifier leaves without a user.

### Utils

A util is a helper object that a modifier uses: a boolean cutter, a lattice, a sweep profile or a mirror target. `lib.util_objects` treats an object as a util if it is a wire or bounds mesh, a plain empty, or a lattice. `set_util` gives an object that display and hides it from renders, and `snapshot_util` and `restore_util` undo that on a cancel. The Scene menu's util tools, and the shortcuts for toggling and capturing utils, find utils through the references between objects, such as modifiers, constraints, drivers, Geometry Nodes inputs and parenting.

### Menus

- **`core.operator_registry.OPERATORS`** has one row for each menu entry, keyed by an ID. A row holds the operator's idname, label, icon and the properties the entry sets, so one operator can have several entries, such as one per boolean operation.
- **Menus** in `ui` list row IDs and `Submenu`s. `by_mode` gives separate lists for object mode and edit mode, and `in_select_mode` shows entries only in the matching mesh select mode.
- **The Create menu,** `RELAY_MT_main`, is a predict menu from `common.predict_menus`. See the Predictions section of `common`'s `AGENTS.md`. It lists its predictions, then every tool of the mode in `RELAY_MT_tools`, linked as Object Tools or Mesh Tools. While predictions are off, or skipped in a heavy scene, it lists every tool inline instead, as `prediction_settings` in `preferences/predictions.py` sets. Its predictors and operator table are in `predict`:
  - **Predictors** subclass `common.predict_engine.PredictorBase`. `ObjectPredictor` reads how many objects are selected from what Blender lists, so it needs no native module. Its `SELECTION.SINGLE` and `SELECTION.PAIR` tokens limit tools that take at most two objects, such as Circular Array, which matches a shape and a count together. `ShapePredictor` passes each selected mesh, with its modifiers applied, to the native module's `MeshShapeAnalyser`, so it is only available if the module loaded. Relay's tools add modifiers, so the next tool is predicted from the shape they give, such as Edge Bevel once a plane is solidified, or Weld once a modifier leaves overlapping vertices. `IntersectionPredictor` passes the selected meshes, with their modifiers applied and their world matrices, to `MeshIntersectionAnalyser`, which checks that every other selected mesh meets the active one, as the boolean tool needs.
  - **In edit mode,** `EditMeshPredictor` passes the active object's edit mesh to the native module's `EditMeshAnalyser`, through `common.predict_edit_mesh`, and `EditObjectPredictor` gives the `EDIT_OBJECT` tokens: whether exactly one mesh is selected, as every mesh tool but Set Origin needs, whether its mesh is shared, which Set Origin cannot move, and whether it has a material slot, which an ID material needs before it can be assigned to faces. Set Vertex Distance, Set Edge Length and Set Quad Size match `VERTICES::SELECTION_IS_NON_COINCIDENT_PAIR`, `EDGES::SELECTION_IS_SEPARATE` and `FACES::SELECTION_IS_SEPARATE_QUADS`, because each tool cancels if the two vertices are in one position, if two of the edges or quads it moves share a vertex, or if one has no length or area.
  - **Relay's own tokens** are in `predict/relay_tokens.py`, for facts about Relay's tools that its predictors read in Python. `ModifierPredictor` gives the `MODIFIERS` tokens, from each selected mesh's modifier stack and whether it has faces once its modifiers are applied. `lib.shading` decides what counts as a smooth by angle modifier: Relay's, found by its node group's tag, or Blender's, found by its group's name. Smooth By Angle and Weighted Normals use it too, and only add their modifier to the selected meshes without one. Apply All Modifiers uses it to keep that modifier in a soft apply. `BevelLimitPredictor` gives the `BEVEL_LIMITS` tokens if every selected mesh has a limit that Vertex Bevel or Edge Bevel would list, read through the tool's own `has_shared_limit`, so both tools are predicted from a limit as well as from a shape. `NamePredictor` gives `DATA.NAME_SYNCABLE` only for data that Name Sync would leave matching its object, so not for linked data, a name another data block already has, or shared data that already matches one of its objects. `common`'s families are for tokens its analysers produce.
  - **The operator table** names each operator set after its row in `core.operator_registry.OPERATORS`, which gives the entry its operator, label, icon and properties. Scores set the order the predictions are listed in, highest first. An entry that several shapes predict, such as Revolve, has one score, so it is listed in the same place for each. A menu is predicted with `menu_entry`, as a link to it, such as `RELAY_MT_align`, which only predictions link to.
  - **Drawing.** `RELAY_MT_main` draws each prediction from its row with `draw_operator`, as the tools submenu does, so a prediction resets the recall properties too. `prediction_row` finds the row by the operator and label the entry was built from.
- **The keymap** opens the Create, Modify and Scene menus through `wm.relay_call_menu`, and binds Toggle Utils and Capture Utils. The bindings are in `config.keymap`, and `postload` registers them.
- **Usage stats.** `wm.relay_call_menu`, a subclass of `common.menus.CallMenuBase`, opts out of being counted and counts the menu it opens with `common.usage_stats.count_menu`. `RelayPreferences` inherits `UsageStatsPreferences`, which adds the setting to the About tab.

### The Overlay

`core.overlay` draws the operator's name, its properties with their shortcuts and hints, and any mesh audit warnings, on the left of the viewport. Its colours come from the theme preferences, and its sizes from `config.overlay` and the overlay preferences. `common.drawing` does the actual GPU drawing, both for the overlay and for each operator's viewport indicators.
