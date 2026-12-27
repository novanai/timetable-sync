import type { Route } from "./+types/generator";
import { Tabs, Title } from "@mantine/core";
import { useCallback, useEffect, useState } from "react";
import SearchSelect from "~/components/SearchSelect";
import UrlBlock from "~/components/UrlBlock";
import {
    emptySelections,
    searchCategoryItems,
    searchSocieties,
    TIMETABLE_CATEGORIES,
    type CategoryId,
    type Option,
    type Selections,
} from "~/lib/api";
import { buildApiUrl } from "~/lib/urls";

export function meta(_args: Route.MetaArgs) {
    return [
        { title: "Timetable URL Generator | TimetableSync" },
        { name: "description", content: "Generate your timetable URL." },
    ];
}

export default function Generator() {
    const [selections, setSelections] = useState<Selections>(emptySelections);
    const [societyOptions, setSocietyOptions] = useState<readonly Option[]>([]);
    const [activeTab, setActiveTab] = useState<CategoryId>(TIMETABLE_CATEGORIES[0].id);

    const [urls, setUrls] = useState({ timetable: "", society: "" });

    // The generated URLs are absolute (they're meant to be pasted into external
    // calendar apps), so they can only be built on the client.
    useEffect(() => {
        const timetableParams = new URLSearchParams();
        for (const { id } of TIMETABLE_CATEGORIES) {
            for (const { value } of selections[id]) {
                timetableParams.append(id, value);
            }
        }

        const societyParams = new URLSearchParams();
        for (const { value } of societyOptions) {
            societyParams.append("society", value);
        }

        setUrls({
            timetable: buildApiUrl("/api/v3/timetable/events", timetableParams),
            society: buildApiUrl("/api/v3/rubric/events", societyParams),
        });
    }, [selections, societyOptions]);

    const updateSelection = useCallback(
        (id: CategoryId) => (options: readonly Option[]) =>
            setSelections((prev) => ({ ...prev, [id]: options })),
        []
    );

    const loadCategoryOptions = useCallback(
        (id: CategoryId) => (query: string) => searchCategoryItems(id, query),
        []
    );

    return (
        <div>
            <Title order={2} mb="xs">
                Timetable
            </Title>

            <Tabs
                value={activeTab}
                onChange={(value) => setActiveTab(value as CategoryId)}
                mb="md"
            >
                <Tabs.List>
                    {TIMETABLE_CATEGORIES.map(({ id, label }) => (
                        <Tabs.Tab key={id} value={id}>
                            {label}
                        </Tabs.Tab>
                    ))}
                </Tabs.List>
            </Tabs>

            <SearchSelect
                key={activeTab}
                name={`select-${activeTab}`}
                placeholder={`Choose ${activeTab}...`}
                searchNoun={activeTab}
                loadOptions={loadCategoryOptions(activeTab)}
                value={selections[activeTab]}
                onChange={updateSelection(activeTab)}
            />

            <UrlBlock url={urls.timetable} />

            <Title order={2} mb="xs">
                Clubs &amp; Societies
            </Title>

            <div style={{ marginBottom: "1rem" }}>
                <SearchSelect
                    name="select-society"
                    placeholder="Choose a society..."
                    searchNoun="society"
                    loadOptions={searchSocieties}
                    value={societyOptions}
                    onChange={setSocietyOptions}
                />
            </div>

            <UrlBlock url={urls.society} />
        </div>
    );
}
