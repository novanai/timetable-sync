import { useCallback, useEffect, useRef } from "react";
import AsyncSelect from "react-select/async";
import type { Option } from "~/lib/api";

const DEBOUNCE_MS = 300;

const selectColours = {
    primary: "var(--color-primary)", // border active
    primary25: "var(--color-base-300)", // active select option background
    danger: "var(--color-error-content)", // remove option 'X'
    dangerLight: "var(--color-error)", // remove option 'X' background
    neutral0: "var(--color-base-100)", // select menu background
    neutral10: "var(--color-base-300)", // selected option background
    neutral20: "oklch(from var(--color-neutral-content) l c h / 0.25)", // border, inner arrow
    neutral50: "var(--color-base-content)", // text
    neutral60: "oklch(from var(--color-neutral-content) l c h / 0.25)", // arrow active
    neutral80: "var(--color-base-content)", // cursor, input text
};

// eslint-disable-next-line @typescript-eslint/no-explicit-any
const selectTheme = (theme: any) => ({
    ...theme,
    colors: {
        ...theme.colors,
        ...selectColours,
    },
});

type ThemeSelectProps = {
    name: string;
    placeholder: string;
    searchNoun: string;
    loadOptions: (query: string) => Promise<Option[]>;
    value: readonly Option[];
    onChange: (value: readonly Option[]) => void;
};

export default function ThemeSelect({
    name,
    placeholder,
    searchNoun,
    loadOptions,
    value,
    onChange,
}: ThemeSelectProps) {
    const timeout = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);

    useEffect(() => () => clearTimeout(timeout.current), []);

    const handleLoadOptions = useCallback(
        (inputValue: string, callback: (options: Option[]) => void) => {
            if (!inputValue) {
                callback([]);
                return;
            }

            clearTimeout(timeout.current);
            timeout.current = setTimeout(async () => {
                try {
                    callback(await loadOptions(inputValue));
                } catch {
                    callback([]);
                }
            }, DEBOUNCE_MS);
        },
        [loadOptions]
    );

    return (
        <AsyncSelect
            isMulti
            name={name}
            cacheOptions
            loadOptions={handleLoadOptions}
            value={value}
            onChange={onChange}
            placeholder={placeholder}
            noOptionsMessage={({ inputValue }) =>
                inputValue
                    ? `No ${searchNoun} matching '${inputValue}'`
                    : `Search for a ${searchNoun}...`
            }
            styles={{
                menuPortal: (base) => ({ ...base, zIndex: 9999 }),
            }}
            theme={selectTheme}
        />
    );
}