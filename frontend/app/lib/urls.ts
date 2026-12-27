export function buildApiUrl(path: string, params?: URLSearchParams): string {
    const query = params?.toString();
    return `${window.location.protocol}//${window.location.host}${path}${query ? `?${query}` : ""}`;
}