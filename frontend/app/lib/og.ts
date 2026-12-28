/**
 * Social/OG metadata helpers.
 *
 * The public site URL is not known at build time — it is deployment-specific —
 * so it comes from the `OG_URL` runtime environment variable (wired through
 * compose.yaml into the frontend container, same pattern as `FRONTEND_PORT`).
 * When it is unset the helpers return `undefined` and the caller omits the
 * corresponding tag rather than emitting a wrong absolute URL.
 *
 * `process` only exists in the Node (SSR) runtime; the `typeof` guard keeps the
 * browser bundle from touching it.
 */
export function absoluteSiteUrl(pathname: string, search = ""): string | undefined {
    const base = typeof process !== "undefined" ? process.env?.OG_URL : undefined;
    if (!base) {
        return undefined;
    }
    return `${base.replace(/\/+$/, "")}${pathname}${search}`;
}