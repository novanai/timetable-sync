export type Option = {
    label: string;
    value: string;
};

export type CategoryId = "course" | "module" | "location";

export const TIMETABLE_CATEGORIES: readonly { id: CategoryId; label: string }[] = [
    { id: "course", label: "Courses" },
    { id: "module", label: "Modules" },
    { id: "location", label: "Locations" },
];

export type Selections = Record<CategoryId, readonly Option[]>;

export const emptySelections = (): Selections => ({ course: [], module: [], location: [] });

/** Per-category async option loaders, stable for the app's lifetime (the
 *  selectors re-fetch whenever their `loadOptions` reference changes). */
export const CATEGORY_LOADERS: Record<CategoryId, (query: string) => Promise<Option[]>> = {
    course: (query) => searchCategoryItems("course", query),
    module: (query) => searchCategoryItems("module", query),
    location: (query) => searchCategoryItems("location", query),
};

/** Flatten selections into the repeated query params the events endpoint takes. */
export function selectionsToParams(selections: Selections): URLSearchParams {
    const params = new URLSearchParams();
    for (const { id } of TIMETABLE_CATEGORIES) {
        for (const { value } of selections[id]) {
            params.append(id, value);
        }
    }
    return params;
}

async function getJSON<T>(url: string, headers?: HeadersInit): Promise<T> {
    const res = await fetch(url, { headers });
    if (!res.ok) {
        throw new Error(`GET ${url} failed: ${res.status} ${res.statusText}`);
    }
    return (await res.json()) as T;
}

type CategoryItem = { name: string; identity?: string; id?: string };

export async function searchCategoryItems(category: CategoryId, query: string): Promise<Option[]> {
    const data = await getJSON<CategoryItem[]>(
        `/api/v3/timetable/category/${category}/items?query=${encodeURIComponent(query)}`
    );
    return data.map((item) => ({ label: item.name, value: item.identity ?? String(item.id ?? "") }));
}

export async function fetchCategoryItemLabel(category: CategoryId, id: string): Promise<Option> {
    const data = await getJSON<{ name: string }>(`/api/v3/timetable/category/${category}/items/${id}`);
    return { label: data.name, value: id };
}

type RubricSociety = { id: string | number; name: string };

export async function searchSocieties(query: string): Promise<Option[]> {
    const data = await getJSON<{ societies?: RubricSociety[] }>(
        `/api/v3/rubric/search/societies?query=${encodeURIComponent(query)}`
    );
    return (data.societies ?? []).map((society) => ({
        label: society.name,
        value: String(society.id),
    }));
}

/** One raw timetable event as returned by the events endpoint. */
export type TimetableEventResource = {
    extras?: {
        summary?: string;
        description?: string;
        location?: string;
        location_long?: string;
        /** Parsed event-name segments; `activity_type` is the raw letter (P/L/T/W/S/E). */
        event_name_data?: { activity_type?: string }[];
    };
    start?: string;
    end?: string;
    staff_member?: string;
    /** Tutorial-group letter ("A", "B", …) for group-locked events, else null.
     *  Grouped summaries also append it as a trailing " (Group X)". */
    group_name?: string | null;
    weeks?: number[];
};

export async function fetchCalendarEvents(selections: Selections): Promise<TimetableEventResource[]> {
    const params = selectionsToParams(selections);
    params.set("extra_details", "all");
    return getJSON(`/api/v3/timetable/events?${params.toString()}`, {
        "media-type": "application/json",
    });
}