# Walimu Edge v0.7b — Appearance

This upgrade applies after v0.7, not directly to v0.6. It changes the existing interface only: Canopy (default), Ocean and Sunrise are complete light workspace palettes with contrasting dark navigation rails. The selection is saved in browser localStorage; no account or remote asset is required. Existing chat storage, API contracts, translation and simulation calculations are unchanged. All simulation diagrams keep their original scientific colours.

The stronger visual hierarchy uses a coloured heading, active subject and mode controls, differentiated learning tools, compact composer, and coloured lesson/lab accents. Theme buttons use accessible labels and pressed state. At narrow widths the controls become swatches with labels available to assistive technology.

Validate using `node --test tests/*.test.mjs`, `npm.cmd run build`, then `npm.cmd run dev` from frontend. Toggle each theme, reload, collapse navigation, switch subjects, change tutoring mode, open the library and all labs, and test translation and streaming. Test mobile widths and keyboard focus. Browser storage may be disabled; appearance selection still works until reload in that case.

This is not a dark mode release. No changes to educational accuracy or inference speed are included.
