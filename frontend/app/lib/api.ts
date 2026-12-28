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

async function getJSON<T>(url: string): Promise<T> {
    const res = await fetch(url);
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

type TimetableEventResource = {
    extras?: {
        summary?: string;
        description?: string;
        location?: string;
        location_long?: string;
        event_name_data?: { activity_type?: string }[];
    };
    start?: string;
    end?: string;
    staff_member?: string;
    weeks?: number[];
};

export async function fetchCalendarEvents(selections: Selections): Promise<TimetableEventResource[]> {
    const params = new URLSearchParams();
    for (const { id } of TIMETABLE_CATEGORIES) {
        for (const { value } of selections[id]) {
            params.append(id, value);
        }
    }
    params.set("extra_details", "all");

    const res = await fetch(`/api/v3/timetable/events?${params.toString()}`, {
        headers: { "media-type": "application/json" },
    });
    if (!res.ok) {
        throw new Error(`GET /api/v3/timetable/events failed: ${res.status} ${res.statusText}`);
    }
    return (await res.json()) as TimetableEventResource[];
}