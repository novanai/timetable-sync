import type { Route } from "./+types/root";
import {
    ActionIcon,
    Anchor,
    AppShell,
    Burger,
    ColorSchemeScript,
    Drawer,
    Group,
    MantineProvider,
    Stack,
    Text,
    useMantineColorScheme,
} from "@mantine/core";
import { useMounted } from "@mantine/hooks";
import { IconBrandGithub, IconMoon, IconSun } from "@tabler/icons-react";
import "@mantine/core/styles.css";
// ‼️ Mantine styles must be imported in this order: core, then dates, then schedule.
import "@mantine/dates/styles.css";
import "@mantine/schedule/styles.css";
import { useState } from "react";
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

function ThemeToggle() {
    const { colorScheme, toggleColorScheme } = useMantineColorScheme();
    // The scheme is read from localStorage, so only render the icon client-side
    // to avoid a hydration mismatch.
    const mounted = useMounted();

    return (
        <ActionIcon variant="subtle" onClick={toggleColorScheme} aria-label="Toggle color scheme">
            {mounted && colorScheme === "dark" ? <IconSun size={20} /> : <IconMoon size={20} />}
        </ActionIcon>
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
                <ThemeToggle />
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
    return (
        <html lang="en">
            <head>
                <meta charSet="utf-8" />
                <meta name="viewport" content="width=device-width, initial-scale=1" />
                <Meta />
                <Links />
                <ColorSchemeScript />
            </head>
            <body>
                <MantineProvider
                    theme={{
                        primaryColor: "blue",
                        fontFamily:
                            '"Inter", ui-sans-serif, system-ui, sans-serif, "Apple Color Emoji", "Segoe UI Emoji", "Segoe UI Symbol", "Noto Color Emoji"',
                    }}
                >
                    <AppShell header={{ height: 60 }} footer={{ height: 80 }} padding="md">
                        <AppShell.Header>
                            <HeaderNav />
                        </AppShell.Header>

                        <AppShell.Main>{children}</AppShell.Main>

                        <AppShell.Footer>
                            <Stack gap={0} align="center" justify="center" h="100%">
                                <Text size="sm" c="dimmed">
                                    Made with ❤️ by{" "}
                                    <Anchor href="https://github.com/novanai">nova</Anchor>
                                </Text>
                                <Text size="sm" c="dimmed">
                                    Powered by{" "}
                                    <Anchor href="https://redbrick.dcu.ie">Redbrick</Anchor>
                                </Text>
                            </Stack>
                        </AppShell.Footer>
                    </AppShell>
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
