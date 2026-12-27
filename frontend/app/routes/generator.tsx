import type { Route } from "./+types/generator";
import { useState, useEffect, useMemo } from "react";
import AsyncSelect from 'react-select/async';
import { Tab, Tabs, TabList, TabPanel } from 'react-tabs';
import { FaClipboard } from "react-icons/fa";

export function meta({ }: Route.MetaArgs) {
    return [
        { title: "Timetable URL Generator | TimetableSync" },
        { name: "description", content: "Generate your timetable URL." },
    ];
}

const select_colours = {
    primary: "var(--color-primary)",  // border active
    // primary75: "",
    // primary50: "",
    primary25: "var(--color-base-300)",  // active select option background
    danger: "var(--color-error-content)",  // remove option 'X'
    dangerLight: "var(--color-error)",  // remove option 'X' background
    neutral0: "var(--color-base-100)",  // select menu background
    // neutral5: "",
    neutral10: "var(--color-base-300)",  // selected option background
    neutral20: "oklch(from var(--color-neutral-content) l c h / 0.25)",  // border, inner arrow
    // neutral30: "",  // border hover
    // neutral40: "",  // "no options" text
    neutral50: "var(--color-base-content)",  // text
    neutral60: "oklch(from var(--color-neutral-content) l c h / 0.25)",  // arrow active
    // neutral70: "",
    neutral80: "var(--color-base-content)",  // cursor, input text
    // neutral90: "",
}

type Option = {
    label: string;
    value: string;
}

type SelectConfig = {
    id: string;
    value: readonly Option[];
    setValue: React.Dispatch<React.SetStateAction<readonly Option[]>>;
};

const createLoadOptions = (group_type: string, category_type: string) => {
    let timeoutId: ReturnType<typeof setTimeout> | null = null;

    return (inputValue: string, callback: (options: Option[]) => void) => {
        if (!inputValue) {
            callback([]);
            return;
        }

        if (timeoutId) {
            clearTimeout(timeoutId);
        }

        timeoutId = setTimeout(async () => {
            try {
                const res = await fetch(
                    `/api/v3/${group_type}/category/${category_type}/items?query=${inputValue}`
                );
                const data = await res.json();

                callback(
                    data.map((item: any) => ({
                        label: item.name,
                        value: item.identity ?? item.id,
                    }))
                );
            } catch (e) {
                callback([]);
            }
        }, 300);
    };
};

const noOptionsMessage = (categoryType: string) => ({ inputValue }: { inputValue: string }) => {
    if (!inputValue) {
        return `Search for a ${categoryType}...`;
    }

    return `No ${categoryType} matching '${inputValue}'`;
};

const createRubricLoadOptions = () => {
    let timeoutId: ReturnType<typeof setTimeout> | null = null;

    return (inputValue: string, callback: (options: Option[]) => void) => {
        if (!inputValue) {
            callback([]);
            return;
        }

        if (timeoutId) {
            clearTimeout(timeoutId);
        }

        timeoutId = setTimeout(async () => {
            try {
                const res = await fetch(
                    `/api/v3/rubric/search/societies?query=${encodeURIComponent(inputValue)}`
                );
                const data = await res.json();

                callback(
                    (data.societies ?? []).map((society: any) => ({
                        label: society.name,
                        value: String(society.id),
                    }))
                );
            } catch (e) {
                callback([]);
            }
        }, 300);
    };
};

export default function Timetable() {
    const [courseOptions, setCourseOptions] = useState<readonly Option[]>([]);
    const [moduleOptions, setModuleOptions] = useState<readonly Option[]>([]);
    const [locationOptions, setLocationOptions] = useState<readonly Option[]>([]);
    const [societyOptions, setSocietyOptions] = useState<readonly Option[]>([]);

    const [timetableURL, setTimetableURL] = useState<string>("");
    const [societyURL, setSocietyURL] = useState<string>("");

    const [timetableCopied, setTimetableCopied] = useState<boolean>(false);
    const [societyCopied, setSocietyCopied] = useState<boolean>(false);

    const rubricLoadOptions = useMemo(() => createRubricLoadOptions(), []);

    const timetable_selects: Array<SelectConfig> = [
        { id: "course", value: courseOptions, setValue: setCourseOptions },
        { id: "module", value: moduleOptions, setValue: setModuleOptions },
        { id: "location", value: locationOptions, setValue: setLocationOptions },
    ]

    useEffect(() => {
        const params = new URLSearchParams();

        timetable_selects.map(({ id, value }) => {
            value.map(({ value }) => {
                params.append(id, value);
            })
        })


        setTimetableURL(`${window.location.protocol}//${window.location.hostname}/api/v3/timetable/events?${params.toString()}`)
    }, [courseOptions, moduleOptions, locationOptions]);

    useEffect(() => {
        const params = new URLSearchParams();

        societyOptions.map(({ value }) => {
            params.append("society", value);
        })


        setSocietyURL(`${window.location.protocol}//${window.location.hostname}/api/v3/rubric/events?${params.toString()}`)
    }, [societyOptions]);

    const handleCopy = async (elementId: string, setValue: React.Dispatch<React.SetStateAction<boolean>>) => {
        const el = document.getElementById(elementId);
        if (!el) return;

        try {
            await navigator.clipboard.writeText(el.innerText);
            setValue(true);
            setTimeout(() => setValue(false), 2000);
        } catch (err) {
            console.error("Copy failed", err);
        }
    };

    return (
        <div className="mx-4 md:mx-16 lg:mx-32">
            <h1 className="text-2xl font-bold mb-2">Timetable</h1>
            <Tabs className="mb-4">
                <TabList>
                    {/* TODO: should be a map from selects */}
                    <Tab>Courses</Tab>
                    <Tab>Modules</Tab>
                    <Tab>Locations</Tab>
                </TabList>

                {timetable_selects.map(({ id, value, setValue }) => {
                    const loadOptions = useMemo(
                        () => createLoadOptions("timetable", id),
                        [id]
                    );
                    return (
                        <TabPanel key={id}>
                            <AsyncSelect
                                isMulti
                                name={`select-${id}`}
                                cacheOptions
                                loadOptions={loadOptions}
                                value={value}
                                onChange={setValue}
                                placeholder={`Choose ${id}...`}
                                noOptionsMessage={noOptionsMessage(id)}
                                styles={{
                                    menuPortal: (base) => ({ ...base, zIndex: 9999 }),
                                }}
                                theme={(theme) => ({
                                    ...theme,
                                    colors: {
                                        ...theme.colors,
                                        ...select_colours,
                                    },
                                })}
                            />
                        </TabPanel>
                    )
                })}
            </Tabs>
            <button
                className={`btn btn-sm mb-2 ${timetableCopied ? "btn-success" : "btn-primary"}`}
                onClick={() => handleCopy("timetable-url", setTimetableCopied)}
            >
                <span className="inline-flex items-center gap-1"><FaClipboard size={16} /> {timetableCopied ? "Copied!" : "Copy URL"}</span>
                
            </button>
            <div id="timetable-url" className="mb-8">
                {timetableURL}
            </div>

            <h1 className="text-2xl font-bold mb-2">Clubs & Societies</h1>
            <div className="mb-4">
                <AsyncSelect
                    isMulti
                    name="select-society"
                    cacheOptions
                    loadOptions={rubricLoadOptions}
                    value={societyOptions}
                    onChange={setSocietyOptions}
                    placeholder="Choose a society..."
                    noOptionsMessage={noOptionsMessage("society")}
                    styles={{
                        menuPortal: (base) => ({ ...base, zIndex: 9999 }),
                    }}
                    theme={(theme) => ({
                        ...theme,
                        colors: {
                            ...theme.colors,
                            ...select_colours,
                        },
                    })}
                />
            </div>
            <button
                className={`btn btn-sm mb-2 ${societyCopied ? "btn-success" : "btn-primary"}`}
                onClick={() => handleCopy("society-url", setSocietyCopied)}
            >
                <span className="inline-flex items-center gap-1"><FaClipboard size={16} /> {societyCopied ? "Copied!" : "Copy URL"}</span>
            </button>
            <div id="society-url" className="mb-8">
                {societyURL}
            </div>
        </div>
    );
}
