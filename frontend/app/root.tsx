import type { Route } from "./+types/root";
import {
    ActionIcon,
    Anchor,
    AppShell,
    Box,
    Burger,
    ColorSchemeScript,
    Drawer,
    Group,
    Menu,
    MantineProvider,
    Stack,
    Text,
} from "@mantine/core";
import { useLocalStorage, useMounted } from "@mantine/hooks";
import { IconBrandGithub, IconCheck, IconPalette } from "@tabler/icons-react";
import "@mantine/core/styles.css";
// ‼️ Mantine styles must be imported in this order: core, then dates, then schedule.
import "@mantine/dates/styles.css";
import "@mantine/schedule/styles.css";
import "./app.css";
import { useEffect, useState } from "react";
import {
    isRouteErrorResponse,
    Link,
    Links,
    Meta,
    Outlet,
    Scripts,
    ScrollRestoration,
    useLocation,
} from "react-router";
import { DEFAULT_THEME_ID, getTheme, THEMES, timetableVariantColorsResolver, type ThemeId } from "~/lib/themes";
import { absoluteSiteUrl } from "~/lib/og";

const pages = [
    { name: "Home", path: "/", external: false },
    { name: "Timetable Viewer", path: "/timetable", external: false },
    { name: "Timetable Generator", path: "/generator", external: false },
    { name: "API Documentation", path: "/api/docs", external: true },
] as const;

type Page = (typeof pages)[number];

function PageLink({ page, onNavigate }: { page: Page; onNavigate?: () => void }) {
    const { pathname } = useLocation();
    const active = !page.external && pathname === page.path;

    return page.external ? (
        <Anchor
            href={page.path}
            target="_blank"
            rel="noopener noreferrer"
            c={active ? undefined : "dimmed"}
            onClick={onNavigate}
        >
            {page.name}
        </Anchor>
    ) : (
        <Anchor
            component={Link}
            to={page.path}
            c={active ? undefined : "dimmed"}
            fw={active ? 600 : 400}
            onClick={onNavigate}
        >
            {page.name}
        </Anchor>
    );
}

function ThemeSwatch({ color }: { color: string }) {
    return (
        <Box
            w={12}
            h={12}
            style={{ borderRadius: "50%", backgroundColor: `var(--mantine-color-${color}-filled)` }}
        />
    );
}

/**
 * Tracks the OS colour scheme via `prefers-color-scheme`, so the "Auto" theme
 * can follow it. Starts as `"light"` on both the server and the first client
 * render (matching SSR), then settles to the real value in an effect — the same
 * deferred-application pattern the theme picker uses for localStorage.
 */
function useSystemColorScheme(): "light" | "dark" {
    const [scheme, setScheme] = useState<"light" | "dark">("light");

    useEffect(() => {
        const query = window.matchMedia("(prefers-color-scheme: dark)");
        const update = () => setScheme(query.matches ? "dark" : "light");
        update();
        query.addEventListener("change", update);
        return () => query.removeEventListener("change", update);
    }, []);

    return scheme;
}

/**
 * Site-wide social meta, rendered once in the Layout head. React 19 hoists
 * `<meta>` tags rendered in the component tree into `<head>`, including in the
 * SSR HTML crawlers see. (`og:url` comes from the `OG_URL` runtime environment
 * variable — see lib/og.ts; the tag is omitted entirely when it is unset.)
 *
 * Note: React Router's route-level `meta` exports *replace* the root's for
 * matched routes, so site-wide defaults live here rather than in a root `meta`
 * export; per-route `og:title`/`og:description` stay in each route's export.
 */
function SiteMeta() {
    const location = useLocation();
    const url = absoluteSiteUrl(location.pathname, location.search);
    return (
        <>
            <meta property="og:site_name" content="TimetableSync" />
            <meta property="og:type" content="website" />
            <meta name="twitter:card" content="summary" />
            {url && <meta property="og:url" content={url} />}
        </>
    );
}

/**
 * Replaces the old daisyUI theme dropdown: each theme is a primary colour
 * plus a light/dark scheme, persisted to localStorage.
 */
function ThemePicker() {
    // getInitialValueInEffect defaults to true, so the first (server) render
    // and the first client render both use the default theme — the stored
    // value is applied in an effect, avoiding a hydration mismatch.
    const [themeId, setThemeId] = useLocalStorage<ThemeId>({
        key: "app-theme",
        defaultValue: DEFAULT_THEME_ID,
    });
    const mounted = useMounted();

    return (
        <Menu position="bottom-end">
            <Menu.Target>
                <ActionIcon variant="subtle" aria-label="Change theme">
                    <IconPalette size={20} />
                </ActionIcon>
            </Menu.Target>
            <Menu.Dropdown>
                {(["System", "Light", "Dark"] as const).map((group) => (
                    <div key={group}>
                        <Menu.Label>{group}</Menu.Label>
                        {THEMES.filter((theme) => theme.group === group).map((theme) => (
                            <Menu.Item
                                key={theme.id}
                                onClick={() => setThemeId(theme.id)}
                                leftSection={<ThemeSwatch color={theme.primaryColor} />}
                                rightSection={
                                    mounted && themeId === theme.id ? <IconCheck size={14} /> : undefined
                                }
                            >
                                {theme.name}
                            </Menu.Item>
                        ))}
                    </div>
                ))}
            </Menu.Dropdown>
        </Menu>
    );
}

function HeaderNav() {
    const [opened, setOpened] = useState(false);

    return (
        <Group h="100%" px="md" gap="md">
            <Burger
                opened={opened}
                onClick={() => setOpened((value) => !value)}
                hiddenFrom="sm"
                size="sm"
            />
            <Anchor component={Link} to="/" size="xl" fw={700} underline="never">
                TimetableSync
            </Anchor>
            <Group visibleFrom="sm" gap="lg">
                {pages.map((page) => (
                    <PageLink key={page.path} page={page} />
                ))}
            </Group>
            <Group gap="xs" ml="auto">
                <ActionIcon
                    component="a"
                    href="https://github.com/novanai/timetable-sync"
                    target="_blank"
                    rel="noopener noreferrer"
                    variant="subtle"
                    aria-label="GitHub repository"
                >
                    <IconBrandGithub size={20} />
                </ActionIcon>
                <ThemePicker />
            </Group>

            <Drawer
                opened={opened}
                onClose={() => setOpened(false)}
                title="Menu"
                position="left"
                size={280}
            >
                <Stack gap="md">
                    {pages.map((page) => (
                        <PageLink
                            key={page.path}
                            page={page}
                            onNavigate={() => setOpened(false)}
                        />
                    ))}
                </Stack>
            </Drawer>
        </Group>
    );
}

export const links: Route.LinksFunction = () => [
    { rel: "preconnect", href: "https://fonts.googleapis.com" },
    {
        rel: "preconnect",
        href: "https://fonts.gstatic.com",
        crossOrigin: "anonymous",
    },
    {
        rel: "stylesheet",
        href: "https://fonts.googleapis.com/css2?family=Inter:ital,opsz,wght@0,14..32,100..900;1,14..32,100..900&display=swap",
    },
];

export function Layout({ children }: { children: React.ReactNode }) {
    const [themeId] = useLocalStorage<ThemeId>({
        key: "app-theme",
        defaultValue: DEFAULT_THEME_ID,
    });
    const theme = getTheme(themeId);
    // The "Auto" theme follows the OS; every other theme forces its scheme.
    const systemScheme = useSystemColorScheme();
    const effectiveScheme = theme.colorScheme === "auto" ? systemScheme : theme.colorScheme;

    return (
        <html lang="en">
            <head>
                <meta charSet="utf-8" />
                <meta name="viewport" content="width=device-width, initial-scale=1" />
                <Meta />
                <Links />
                <ColorSchemeScript />
                <SiteMeta />
            </head>
            {/* Per-theme page tint (daisyUI-style); Mantine surfaces (header,
                inputs, modals) keep their scheme-standard colours and sit on
                top of it. */}
            <body style={{ backgroundColor: theme.background }}>
                <MantineProvider
                    forceColorScheme={effectiveScheme}
                    theme={{
                        primaryColor: theme.primaryColor,
                        variantColorResolver: timetableVariantColorsResolver,
                        fontFamily:
                            '"Inter", ui-sans-serif, system-ui, sans-serif, "Apple Color Emoji", "Segoe UI Emoji", "Segoe UI Symbol", "Noto Color Emoji"',
                    }}
                >
                    <AppShell header={{ height: 60 }} padding="md">
                        <AppShell.Header>
                            <HeaderNav />
                        </AppShell.Header>

                        <AppShell.Main>{children}</AppShell.Main>
                    </AppShell>
                    <Box component="footer" pb="md">
                        <Stack gap={0} align="center">
                            <Text size="sm" c="dimmed">
                                Made with ❤️ by{" "}
                                <Anchor
                                    href="https://github.com/novanai"
                                    target="_blank"
                                    rel="noopener noreferrer"
                                >
                                    nova
                                </Anchor>
                            </Text>
                            <Text size="sm" c="dimmed">
                                Powered by{" "}
                                <Anchor
                                    href="https://redbrick.dcu.ie"
                                    target="_blank"
                                    rel="noopener noreferrer"
                                >
                                    Redbrick
                                </Anchor>
                            </Text>
                        </Stack>
                    </Box>
                </MantineProvider>
                <ScrollRestoration />
                <Scripts />
            </body>
        </html>
    );
}

export default function App() {
    return <Outlet />;
}

export function ErrorBoundary({ error }: Route.ErrorBoundaryProps) {
    let message = "Oops!";
    let details = "An unexpected error occurred.";
    let stack: string | undefined;

    if (isRouteErrorResponse(error)) {
        message = error.status === 404 ? "404" : "Error";
        details =
            error.status === 404
                ? "The requested page could not be found."
                : error.statusText || details;
    } else if (import.meta.env.DEV && error && error instanceof Error) {
        details = error.message;
        stack = error.stack;
    }

    return (
        <main>
            <h1>{message}</h1>
            <p>{details}</p>
            {stack && (
                <pre style={{ width: "100%", padding: "1rem", overflowX: "auto" }}>
                    <code>{stack}</code>
                </pre>
            )}
        </main>
    );
}
