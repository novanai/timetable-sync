import { MultiSelect } from "@mantine/core";
import { useDebouncedValue } from "@mantine/hooks";
import { useEffect, useMemo, useRef, useState } from "react";
import type { Option } from "~/lib/api";

const DEBOUNCE_MS = 300;

type SearchSelectProps = {
    name: string;
    /** Label rendered above the select; omit to rely on the placeholder alone. */
    label?: string;
    placeholder: string;
    /** Noun used in the empty/no-options messages, e.g. "course". */
    searchNoun: string;
    /** Resolves the options for a search query. */
    loadOptions: (query: string) => Promise<Option[]>;
    value: readonly Option[];
    onChange: (value: readonly Option[]) => void;
    /** Close the dropdown after each selection (useful when most people only pick one item). */
    closeOnSelect?: boolean;
};

/**
 * Searchable multi-select that loads options asynchronously as the user types.
 * Fetched options are accumulated in a cache so that selected pills keep their
 * labels even when later searches no longer return them.
 */
export default function SearchSelect({
    name,
    label,
    placeholder,
    searchNoun,
    loadOptions,
    value,
    onChange,
    closeOnSelect = false,
}: SearchSelectProps) {
    const inputRef = useRef<HTMLInputElement>(null);
    const [search, setSearch] = useState("");
    const [debouncedSearch] = useDebouncedValue(search, DEBOUNCE_MS);
    const [options, setOptions] = useState<readonly Option[]>([]);
    const [loading, setLoading] = useState(false);

    useEffect(() => {
        if (!debouncedSearch) {
            return;
        }

        let cancelled = false;
        setLoading(true);
        loadOptions(debouncedSearch)
            .then((fetched) => {
                if (cancelled) return;
                setOptions((prev) => {
                    const known = new Map(prev.map((option) => [option.value, option]));
                    for (const option of fetched) {
                        known.set(option.value, option);
                    }
                    return [...known.values()];
                });
            })
            .catch((err) => {
                console.error(`Failed to load ${searchNoun} options`, err);
            })
            .finally(() => {
                if (!cancelled) setLoading(false);
            });

        return () => {
            cancelled = true;
        };
    }, [debouncedSearch, loadOptions, searchNoun]);

    // Options known to the component: everything fetched so far, plus whatever
    // the parent has selected (e.g. deep-linked values whose labels were
    // resolved elsewhere) so their pills can render labels, not raw values.
    const data = useMemo(() => {
        const known = new Map(options.map((option) => [option.value, option]));
        for (const option of value) {
            if (!known.has(option.value)) {
                known.set(option.value, option);
            }
        }
        return [...known.values()];
    }, [options, value]);

    return (
        <MultiSelect
            ref={inputRef}
            name={name}
            label={label}
            placeholder={placeholder}
            searchable
            clearable
            data={data}
            value={value.map((option) => option.value)}
            onChange={(values) => {
                if (closeOnSelect) {
                    // Blur closes the dropdown for searchable selects; also reset
                    // the search so reopening shows the full option list.
                    inputRef.current?.blur();
                    setSearch("");
                }
                onChange(
                    values.map(
                        (optionValue) =>
                            data.find((option) => option.value === optionValue) ?? {
                                label: optionValue,
                                value: optionValue,
                            }
                    )
                );
            }}
            searchValue={search}
            onSearchChange={setSearch}
            loading={loading}
            nothingFoundMessage={
                search
                    ? `No ${searchNoun} matching '${search}'`
                    : `Search for a ${searchNoun}...`
            }
        />
    );
}
