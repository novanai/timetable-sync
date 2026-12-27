import type { Route } from "./+types/timetable";
import { useCallback, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router";
import { Tab, Tabs, TabList, TabPanel } from "react-tabs";
import { Calendar, Views } from "react-big-calendar";
import type { View } from "react-big-calendar";
import ThemeSelect from "~/components/ThemeSelect";
import {
    emptySelections,
    fetchCalendarEvents,
    fetchCategoryItemLabel,
    searchCategoryItems,
    TIMETABLE_CATEGORIES,
    type CategoryId,
    type Option,
    type Selections,
} from "~/lib/api";
import {
    eventColor,
    formatWeeks,
    localizer,
    parseCalendarEvents,
    type TimetableCalendarEvent,
} from "~/lib/calendar";

export function meta(_args: Route.MetaArgs) {
    return [
        { title: "Timetable Viewer | TimetableSync" },
        { name: "description", content: "View your timetable." },
    ];
}

export default function Timetable() {
    const [searchParams, setSearchParams] = useSearchParams();

    const [selections, setSelections] = useState<Selections>(() => {
        const initial = emptySelections();
        for (const { id } of TIMETABLE_CATEGORIES) {
            initial[id] = searchParams.getAll(id).map((value) => ({ label: value, value }));
        }
        return initial;
    });

    const [events, setEvents] = useState<TimetableCalendarEvent[]>([]);
    const [selectedEvent, setSelectedEvent] = useState<TimetableCalendarEvent | null>(null);
    const [view, setView] = useState<View>(Views.WEEK);

    useEffect(() => {
        for (const { id } of TIMETABLE_CATEGORIES) {
            const ids = searchParams.getAll(id);
            if (ids.length === 0) continue;

            Promise.all(ids.map((value) => fetchCategoryItemLabel(id, value))).then((options) => {
                setSelections((prev) => ({ ...prev, [id]: options }));
            });
        }
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, []);

    useEffect(() => {
        setSearchParams(
            (prev) => {
                const next = new URLSearchParams(prev);
                for (const { id } of TIMETABLE_CATEGORIES) {
                    next.delete(id);
                    for (const { value } of selections[id]) {
                        next.append(id, value);
                    }
                }
                return next;
            },
            { replace: true }
        );
    }, [selections, setSearchParams]);

    useEffect(() => {
        const hasSelections = TIMETABLE_CATEGORIES.some(({ id }) => selections[id].length > 0);
        if (!hasSelections) {
            setEvents([]);
            return;
        }

        let cancelled = false;
        fetchCalendarEvents(selections)
            .then((data) => {
                if (!cancelled) setEvents(parseCalendarEvents(data));
            })
            .catch((err) => {
                console.error("Failed to load timetable events", err);
                if (!cancelled) setEvents([]);
            });

        return () => {
            cancelled = true;
        };
    }, [selections]);

    useEffect(() => {
        setView(window.innerWidth > 768 ? Views.WEEK : Views.DAY);
    }, []);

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
        <>
            <main>
                <div className="mx-4 md:mx-16 lg:mx-32">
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
                </div>

                <Calendar
                    localizer={localizer}
                    defaultDate={new Date()}
                    view={view}
                    views={[Views.WEEK, Views.DAY]}
                    onView={setView}
                    min={new Date(0, 0, 0, 8, 0)}
                    max={new Date(0, 0, 0, 20, 0)}
                    style={{ height: "960px" }}
                    step={60}
                    timeslots={1}
                    events={events}
                    onSelectEvent={setSelectedEvent}
                    eventPropGetter={(event) => ({
                        style: { backgroundColor: eventColor(event.title as string) },
                    })}
                    components={{
                        event: ({ event }) => (
                            <div>
                                <p><b>{event.title}</b></p>
                                <p>📄 {event.resource.extras?.description}</p>
                                <p>📍 {event.resource.extras?.location}</p>
                            </div>
                        ),
                    }}
                />
            </main>

            {selectedEvent && (
                <dialog className="modal modal-open duration-200 motion-reduce:duration-0">
                    <div className="modal-box">
                        <button
                            className="btn btn-sm btn-circle btn-ghost absolute right-2 top-2"
                            onClick={() => setSelectedEvent(null)}
                        >
                            ✕
                        </button>

                        <h3 className="text-lg font-bold mb-2">{selectedEvent.title}</h3>
                        <p>
                            🕑 <b>Time:</b>{" "}
                            {selectedEvent.start && localizer.format(selectedEvent.start, "HH:mm")}-
                            {selectedEvent.end && localizer.format(selectedEvent.end, "HH:mm")} •{" "}
                            {selectedEvent.start &&
                                localizer.format(selectedEvent.start, "dddd, D MMMM YYYY")}
                        </p>
                        <p>📄 <b>Details:</b> {selectedEvent.resource.extras?.description}</p>
                        <p>📍 <b>Location:</b> {selectedEvent.resource.extras?.location_long}</p>
                        {selectedEvent.resource.staff_member && (
                            <p>🧑‍🏫 <b>Staff:</b> {selectedEvent.resource.staff_member}</p>
                        )}
                        {selectedEvent.resource.weeks && (
                            <p>🗓️ <b>Weeks:</b> {formatWeeks(selectedEvent.resource.weeks)}</p>
                        )}
                    </div>

                    <form method="dialog" className="modal-backdrop">
                        <button onClick={() => setSelectedEvent(null)} className="cursor-default"></button>
                    </form>
                </dialog>
            )}
        </>
    );
}