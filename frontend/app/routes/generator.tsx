import type { Route } from "./+types/generator";
import { Button, Container, Stack, Title } from "@mantine/core";
import { useEffect, useMemo, useState } from "react";
import { IconX } from "@tabler/icons-react";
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

    // Stable per-category option loaders (SearchSelect re-fetches whenever its
    // loadOptions reference changes, so these are memoised once).
    const loadOptions = useMemo(() => {
        const loaders = {} as Record<CategoryId, (query: string) => Promise<Option[]>>;
        for (const { id } of TIMETABLE_CATEGORIES) {
            loaders[id] = (query) => searchCategoryItems(id, query);
        }
        return loaders;
    }, []);

    const hasSelections =
        TIMETABLE_CATEGORIES.some(({ id }) => selections[id].length > 0) ||
        societyOptions.length > 0;

    return (
        <Container size="sm">
            <Title order={2} mb="xs">
                Timetable
            </Title>

            <Stack gap="md" mb="md">
                {TIMETABLE_CATEGORIES.map(({ id, label }) => (
                    <SearchSelect
                        key={id}
                        name={`select-${id}`}
                        label={label}
                        placeholder={`Choose ${id}s...`}
                        searchNoun={id}
                        loadOptions={loadOptions[id]}
                        value={selections[id]}
                        onChange={(options) =>
                            setSelections((prev) => ({ ...prev, [id]: options }))
                        }
                        closeOnSelect
                    />
                ))}
                {hasSelections && (
                    <Button
                        variant="subtle"
                        color="red"
                        size="compact-sm"
                        style={{ alignSelf: "flex-start" }}
                        leftSection={<IconX size={14} />}
                        onClick={() => {
                            setSelections(emptySelections);
                            setSocietyOptions([]);
                        }}
                    >
                        Clear all
                    </Button>
                )}
            </Stack>

            <UrlBlock url={urls.timetable} />

            <Title order={2} mb="xs">
                Clubs &amp; Societies
            </Title>

            <Stack gap="md" mb="md">
                <SearchSelect
                    name="select-society"
                    label="Club / Society"
                    placeholder="Choose a society..."
                    searchNoun="society"
                    loadOptions={searchSocieties}
                    value={societyOptions}
                    onChange={setSocietyOptions}
                    closeOnSelect
                />
            </Stack>

            <UrlBlock url={urls.society} />
        </Container>
    );
}
