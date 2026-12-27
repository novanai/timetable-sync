import type { Route } from "./+types/generator";
import { useCallback, useEffect, useMemo, useState } from "react";
import { Tab, Tabs, TabList, TabPanel } from "react-tabs";
import ThemeSelect from "~/components/ThemeSelect";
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

    const [urls, setUrls] = useState({ timetable: "", society: "" });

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

    const loadOptions = useMemo(() => {
        const loaders = {} as Record<CategoryId, (query: string) => Promise<Option[]>>;
        for (const { id } of TIMETABLE_CATEGORIES) {
            loaders[id] = (query) => searchCategoryItems(id, query);
        }
        return loaders;
    }, []);

    return (
        <div className="mx-4 md:mx-16 lg:mx-32">
            <h1 className="text-2xl font-bold mb-2">Timetable</h1>

            <Tabs className="mb-4">
                <TabList>
                    {TIMETABLE_CATEGORIES.map(({ id, label }) => (
                        <Tab key={id}>{label}</Tab>
                    ))}
                </TabList>

                {TIMETABLE_CATEGORIES.map(({ id }) => (
                    <TabPanel key={id}>
                        <ThemeSelect
                            name={`select-${id}`}
                            placeholder={`Choose ${id}...`}
                            searchNoun={id}
                            loadOptions={loadOptions[id]}
                            value={selections[id]}
                            onChange={updateSelection(id)}
                        />
                    </TabPanel>
                ))}
            </Tabs>

            <UrlBlock url={urls.timetable} />

            <h1 className="text-2xl font-bold mb-2">Clubs &amp; Societies</h1>

            <div className="mb-4">
                <ThemeSelect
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