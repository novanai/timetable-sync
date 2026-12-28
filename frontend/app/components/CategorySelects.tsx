import SearchSelect from "~/components/SearchSelect";
import {
    CATEGORY_LOADERS,
    TIMETABLE_CATEGORIES,
    type CategoryId,
    type Option,
    type Selections,
} from "~/lib/api";

type CategorySelectsProps = {
    selections: Selections;
    onChange: (id: CategoryId, options: readonly Option[]) => void;
};

/** The course/module/location search selects, shared by the timetable viewer
 *  and the URL generator. */
export default function CategorySelects({ selections, onChange }: CategorySelectsProps) {
    return (
        <>
            {TIMETABLE_CATEGORIES.map(({ id, label }) => (
                <SearchSelect
                    key={id}
                    name={`select-${id}`}
                    label={label}
                    placeholder={`Choose ${id}s...`}
                    searchNoun={id}
                    loadOptions={CATEGORY_LOADERS[id]}
                    value={selections[id]}
                    onChange={(options) => onChange(id, options)}
                    closeOnSelect
                />
            ))}
        </>
    );
}