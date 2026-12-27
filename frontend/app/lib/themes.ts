import type { MantineColor } from "@mantine/core";

export type ThemeId = "winter" | "bumblebee" | "emerald" | "night" | "dracula" | "forest";

export interface AppTheme {
    id: ThemeId;
    /** Display name shown in the theme picker. */
    name: string;
    group: "Light" | "Dark";
    primaryColor: MantineColor;
    colorScheme: "light" | "dark";
}

/**
 * The old daisyUI theme set, mapped onto Mantine theme colours:
 * winter → blue, bumblebee → yellow, emerald → green (light schemes);
 * night → blue, dracula → pink, forest → teal (dark schemes).
 */
export const THEMES: readonly AppTheme[] = [
    { id: "winter", name: "Blue", group: "Light", primaryColor: "blue", colorScheme: "light" },
    {
        id: "bumblebee",
        name: "Yellow",
        group: "Light",
        primaryColor: "yellow",
        colorScheme: "light",
    },
    { id: "emerald", name: "Green", group: "Light", primaryColor: "green", colorScheme: "light" },
    { id: "night", name: "Blue", group: "Dark", primaryColor: "blue", colorScheme: "dark" },
    { id: "dracula", name: "Pink", group: "Dark", primaryColor: "pink", colorScheme: "dark" },
    { id: "forest", name: "Green", group: "Dark", primaryColor: "teal", colorScheme: "dark" },
];

export const DEFAULT_THEME_ID: ThemeId = "winter";

export function getTheme(id: ThemeId): AppTheme {
    return THEMES.find((theme) => theme.id === id) ?? THEMES[0];
}