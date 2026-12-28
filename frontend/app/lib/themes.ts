import { defaultVariantColorsResolver, parseThemeColor } from "@mantine/core";
import type { MantineColor, VariantColorsResolver } from "@mantine/core";

export type ThemeId = "auto" | "winter" | "bumblebee" | "emerald" | "night" | "dracula" | "forest";

export interface AppTheme {
    id: ThemeId;
    /** Display name shown in the theme picker. */
    name: string;
    group: "System" | "Light" | "Dark";
    primaryColor: MantineColor;
    colorScheme: "light" | "dark" | "auto";
    /** Page background tint (daisyUI-style); applied to `<body>` in root.tsx. */
    background: string;
}

/**
 * The old daisyUI theme set, mapped onto Mantine theme colours:
 * winter → blue, bumblebee → yellow, emerald → green (light schemes);
 * night → blue, dracula → pink, forest → teal (dark schemes).
 */
export const THEMES: readonly AppTheme[] = [
    {
        id: "auto",
        name: "Auto (system)",
        group: "System",
        primaryColor: "blue",
        colorScheme: "auto",
        // Follows the OS scheme, so defer to Mantine's own body colour.
        background: "var(--mantine-color-body)",
    },
    {
        id: "winter",
        name: "Blue",
        group: "Light",
        primaryColor: "blue",
        colorScheme: "light",
        background: "#eef4fb",
    },
    {
        id: "bumblebee",
        name: "Yellow",
        group: "Light",
        primaryColor: "yellow",
        colorScheme: "light",
        background: "#fcf7e6",
    },
    {
        id: "emerald",
        name: "Green",
        group: "Light",
        primaryColor: "green",
        colorScheme: "light",
        background: "#edf7f0",
    },
    {
        id: "night",
        name: "Blue",
        group: "Dark",
        primaryColor: "blue",
        colorScheme: "dark",
        background: "#151a24",
    },
    {
        id: "dracula",
        name: "Pink",
        group: "Dark",
        primaryColor: "pink",
        colorScheme: "dark",
        background: "#241e2e",
    },
    {
        id: "forest",
        name: "Green",
        group: "Dark",
        primaryColor: "teal",
        colorScheme: "dark",
        background: "#121b17",
    },
];

export const DEFAULT_THEME_ID: ThemeId = "winter";

export function getTheme(id: ThemeId): AppTheme {
    return THEMES.find((theme) => theme.id === id) ?? THEMES[0];
}

/**
 * Custom Mantine variant name stamped on every timetable event block
 * (`parseScheduleEvents`), so `timetableVariantColorsResolver` below can
 * treat event backgrounds differently from every other variant-coloured
 * component in the app. `@mantine/schedule` types `variant` as
 * `'filled' | 'light'` but passes any string through to the theme's
 * variant colour resolver at runtime.
 */
export const TIMETABLE_EVENT_VARIANT = "timetable";

/**
 * Theme-wide variant colour resolver, wired into `MantineProvider` in
 * root.tsx. Only the `"timetable"` variant is customised: schedule's default
 * `"light"` variant resolves to `var(--mantine-color-<c>-light)`, whose value
 * Mantine's generated stylesheet flips per colour scheme — a ~5% wash in light
 * mode (too pale) and a fully opaque shade in dark mode (too solid). Instead we
 * mix `--tt-event-tint` (defined per scheme in app.css) of the colour's
 * shade-8 "filled" value, giving a medium translucent tint in both schemes.
 * All other variants fall through to Mantine's default resolver untouched.
 */
export const timetableVariantColorsResolver: VariantColorsResolver = ({
    color,
    theme,
    variant,
    ...rest
}) => {
    if (variant !== TIMETABLE_EVENT_VARIANT) {
        return defaultVariantColorsResolver({ color, theme, variant, ...rest });
    }

    const parsed = parseThemeColor({ color: color ?? theme.primaryColor, theme });
    // Shade-8 (`-filled`) variables are scheme-independent open-color values,
    // so the tint behaves the same in both schemes; only the alpha knob
    // (`--tt-event-tint`) differs.
    const base = parsed.isThemeColor
        ? `var(--mantine-color-${parsed.color}-filled)`
        : String(color);
    const background = `color-mix(in srgb, ${base} var(--tt-event-tint), transparent)`;

    return {
        background,
        // Same as the resting background: the hover cue comes from the
        // brightness filter in app.css, not a second colour shift.
        hover: background,
        color: parsed.isThemeColor
            ? `var(--mantine-color-${parsed.color}-light-color)`
            : "inherit",
        border: "none",
    };
};