import type { Route } from "./+types/generator";
import { Button, Container, Stack, Title } from "@mantine/core";
import { IconX } from "@tabler/icons-react";
import { useMemo, useState } from "react";
import SearchSelect from "~/components/SearchSelect";
import UrlBlock from "~/components/UrlBlock";
import CategorySelects from "~/components/CategorySelects";
import {
    emptySelections,
    searchSocieties,
    selectionsToParams,
    type Option,
    type Selections,
} from "~/lib/api";

export function meta(_args: Route.MetaArgs) {
    return [
        { title: "Timetable URL Generator | TimetableSync" },
        { name: "description", content: "Generate your timetable URL." },
        { property: "og:title", content: "Timetable URL Generator | TimetableSync" },
        { property: "og:description", content: "Generate your timetable URL." },
    ];
}

/** Absolute URL for an API path, for pasting into external calendar apps —
 *  only possible on the client, so it renders empty during SSR. */
function buildApiUrl(path: string, params: URLSearchParams): string {
    if (typeof window === "undefined") {
        return "";
    }
    const query = params.toString();
    return `${window.location.protocol}//${window.location.host}${path}${query ? `?${query}` : ""}`;
}

export default function Generator() {
    const [selections, setSelections] = useState<Selections>(emptySelections);
    const [societyOptions, setSocietyOptions] = useState<readonly Option[]>([]);

    const urls = useMemo(() => {
        const societyParams = new URLSearchParams();
        for (const { value } of societyOptions) {
            societyParams.append("society", value);
        }
        return {
            timetable: buildApiUrl("/api/v3/timetable/events", selectionsToParams(selections)),
            society: buildApiUrl("/api/v3/rubric/events", societyParams),
        };
    }, [selections, societyOptions]);

    const hasSelections =
        selections.course.length > 0 || selections.module.length > 0 ||
        selections.location.length > 0 || societyOptions.length > 0;

    return (
        <Container size="sm">
            <Title order={2} mb="xs">
                Timetable
            </Title>

            <Stack gap="md" mb="md">
                <CategorySelects
                    selections={selections}
                    onChange={(id, options) => setSelections((prev) => ({ ...prev, [id]: options }))}
                />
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